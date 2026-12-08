#!/bin/bash
set -eu
cd /home/lele/ai-provider/experiments/qwen4-20261206/build-74e7f44
exec > vulkan.log 2>&1
trap 'touch vulkan.failed' ERR
if test ! -d src-vulkan; then cp -a --reflink=auto src src-vulkan; fi
shader=src-vulkan/ggml/src/ggml-vulkan/vulkan-shaders/types.glsl
if grep -qxF 'shared int8_t kvalues_mxfp4[16];' "$shader"; then sed -i 's/^shared int8_t kvalues_mxfp4\[16\];/shared int kvalues_mxfp4[16];/' "$shader"; fi
grep -qxF 'shared int kvalues_mxfp4[16];' "$shader"
sdk=/mnt/lab/ai-provider-build/1.4.363.0/x86_64
export VULKAN_SDK="$sdk" PATH="$sdk/bin:$PATH" LD_LIBRARY_PATH="$sdk/lib"
cmake -S src-vulkan -B vulkan -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON -DGGML_HIP=OFF -DGGML_CUDA=OFF -DCMAKE_PREFIX_PATH="$sdk" -DVulkan_GLSLC_EXECUTABLE="$sdk/bin/glslc" -DVulkan_INCLUDE_DIR="$sdk/include" -DVulkan_LIBRARY=/lib/x86_64-linux-gnu/libvulkan.so.1 -DSPIRV-Headers_DIR="$sdk/share/cmake/SPIRV-Headers" -DGGML_NATIVE=ON -DGGML_AVX=ON -DGGML_AVX2=OFF -DGGML_FMA=OFF -DGGML_F16C=ON -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF
cmake --build vulkan --target llama-server -j12
LD_LIBRARY_PATH="$PWD/vulkan/bin:/home/lele/ai-provider/runtimes/mi50-vulkan" vulkan/bin/llama-server --help > vulkan-help.txt
sha256sum source.tar.gz vulkan/bin/llama-server vulkan/bin/libllama.so* > vulkan-sha256.txt
touch vulkan.ready
