#!/bin/bash
set -euo pipefail
: "${C:?directory with patched HIP headers and objects}" "${SHARD:?GGUF shard with output.weight}"
: "${GPU_RENDER:?MI50 render device}" "${MI50_LOCK:?existing shared operator lock}"
d=$(cd "$(dirname "$0")" && pwd)
if fuser -s "$GPU_RENDER"; then echo 'MI50 occupied' >&2; exit 1; fi
docker run --rm --pull never --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
  --user "$(id -u):$(id -g)" --group-add "$(stat -c %g "$GPU_RENDER")" --group-add "$(stat -c %g /dev/kfd)" \
  --memory 6g --memory-swap 6g --ulimit memlock=-1:-1 --tmpfs /tmp:rw,exec,size=512m \
  --device "$GPU_RENDER" --device /dev/kfd -e COLI_CUDA_BD_FLOAT=1 -e COLI_LAB_Q38_PREFILL_Q8_FLOAT=1 \
  --mount "type=bind,src=$(realpath "$C"),dst=/src/c,readonly" \
  --mount "type=bind,src=$d,dst=/test,readonly" \
  --mount "type=bind,src=$(realpath "$SHARD"),dst=/weights.gguf,readonly" \
  --mount "type=bind,src=$(realpath "$MI50_LOCK"),dst=/run/mi50.lock,readonly" \
  --entrypoint /usr/bin/flock sha256:cf58147b4467a7ae65b3023b4ca1c9b99fb1b69d1ac431d6260b317e49e184cd \
  -n -F /run/mi50.lock bash -ec '
   cd /src/c
   g++ -D__HIP_PLATFORM_AMD__ -I/opt/rocm/include -I. -O2 -march=ivybridge -mno-avx2 -mno-fma \
       /test/fixture.cpp backend_cuda.o cu_xb.o -o /tmp/probe -L/opt/rocm/lib -Wl,-rpath,/opt/rocm/lib -lamdhip64 -pthread
   offset=$(python3 -c "import json; print(json.load(open(\"/test/input.json\"))[\"offset\"])" )
   exec /tmp/probe /weights.gguf "$offset" /test/activation.f32 /test/ids.i32'
