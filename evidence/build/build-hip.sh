#!/bin/bash
set -eu
cd /home/lele/ai-provider/experiments/qwen4-20261206/build-74e7f44
exec > hip.log 2>&1
trap 'touch hip.failed' ERR
docker run --rm --name qwen4-compile-74e7f44 --network none --user "$(id -u):$(id -g)" -v "$PWD/src:/src:ro" -v "$PWD/hip:/build" local/rocm72-gfx906:1 bash -ec 'cmake -S /src -B /build -DCMAKE_BUILD_TYPE=Release -DGGML_HIP=ON -DGPU_TARGETS=gfx906 -DAMDGPU_TARGETS=gfx906 -DGGML_HIP_NO_VMM=ON -DGGML_HIP_GRAPHS=ON -DCMAKE_PREFIX_PATH=/opt/rocm -DCMAKE_HIP_COMPILER=/opt/rocm/llvm/bin/clang++ -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF && cmake --build /build --target llama-server -j12'
base=/home/lele/ai-provider/runtimes/mi50-rocm72
LD_LIBRARY_PATH="$PWD/hip/bin:$base" "$PWD/hip/bin/llama-server" --help > hip-help.txt
sha256sum source.tar.gz hip/bin/llama-server hip/bin/libllama.so* > hip-sha256.txt
touch hip.ready
