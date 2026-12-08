#!/bin/bash
set -eu
cd /home/lele/ai-provider/experiments/qwen4-20261206/build-74e7f44
exec > hip633.log 2>&1
trap 'touch hip633.failed' ERR
docker build -t local/qwen4-rocm633-gfx906:1 rocm633
mkdir -p hip633
docker run --rm --network none --user "$(id -u):$(id -g)" -v "$PWD/src:/src:ro" -v "$PWD/hip633:/build" local/qwen4-rocm633-gfx906:1 /bin/bash -ec '
    cmake -S /src -B /build -DCMAKE_BUILD_TYPE=Release -DGGML_HIP=ON \
        -DGPU_TARGETS=gfx906 -DAMDGPU_TARGETS=gfx906 -DGGML_HIP_NO_VMM=ON \
        -DGGML_HIP_GRAPHS=ON -DCMAKE_PREFIX_PATH=/opt/rocm \
        -DCMAKE_HIP_COMPILER=/opt/rocm/llvm/bin/clang++ -DLLAMA_USE_PREBUILT_UI=OFF \
        -DLLAMA_BUILD_UI=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF
    cmake --build /build --target llama-server -j12
    mkdir -p /build/runtime/rocblas/library
    ldd /build/bin/libggml-hip.so > /build/runtime/linked.txt
    awk "/=> \\/opt\\/rocm/{print \$3}" /build/runtime/linked.txt | while read -r lib; do cp -L "$lib" "/build/runtime/$(basename "$lib")"; done
    cp /opt/rocm/lib/rocblas/library/*gfx906* /build/runtime/rocblas/library/
    cp /opt/rocm/.info/version /build/runtime/ROCM_VERSION
'
export LD_LIBRARY_PATH="$PWD/hip633/bin:$PWD/hip633/runtime"
hip633/bin/llama-server --help > hip633-help.txt
sha256sum source.tar.gz hip633/bin/llama-server hip633/runtime/librocblas.so* > hip633-sha256.txt
touch hip633.ready
