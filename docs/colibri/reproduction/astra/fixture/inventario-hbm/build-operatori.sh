#!/bin/bash
# SRC contains the restored projection variant (its c directory is C); OUT is the writable destination.
set -euo pipefail
: "${C:?original c directory with projection objects}" "${OUT:?destination}"
base=$(cd "$(dirname "$0")" && pwd)
C=$(realpath "$C")
mkdir -p "$OUT"
OUT=$(realpath "$OUT")
patch --batch --fuzz=0 -o "$OUT/qwen38.c" "$C/qwen38.c" "$base/$1/qwen38.patch"
case "$1" in
hip)
    docker run --rm --pull never --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
        --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,exec,size=2g -e SOURCE_DATE_EPOCH="$(date -u -d '2026-12-20 23:54:36 UTC' +%s)" \
        -v "$C:/source:ro" -v "$OUT:/out" -w /source --entrypoint gcc \
        sha256:cf58147b4467a7ae65b3023b4ca1c9b99fb1b69d1ac431d6260b317e49e184cd \
        -I/source -O3 -march=ivybridge -mno-avx2 -mno-fma -mno-fma4 -fopenmp -pthread -DCOLI_CUDA -DCOLI_LAB_HIP_GTT \
        /out/qwen38.c qwen36_tier.o backend_cuda.o cuda_chain.o cu_xb.o cu_tier.o hip_lab_gtt.o -o /out/qwen38 \
        -lm -L/opt/rocm/lib -Wl,-rpath,/opt/rocm/lib -lamdhip64 -ldrm_amdgpu -lstdc++
    ;;
vulkan)
    : "${SDK:?Vulkan SDK}"
    export SOURCE_DATE_EPOCH=$(date -u -d '2026-12-21 06:40:26 UTC' +%s)
    cd "$C"
    C_INCLUDE_PATH="$SDK/include" gcc -I. -O3 -march=ivybridge -mno-avx2 -mno-fma -fopenmp -pthread -DCOLI_VULKAN \
        "$OUT/qwen38.c" backend_vulkan.o vk_tier.o vk_chain.o -o "$OUT/qwen38" -lm -ldl
    ;;
*) exit 2 ;;
esac
sha256sum "$OUT/qwen38"
