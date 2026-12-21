#!/bin/bash
set -euo pipefail
export HIPCC_COMPILE_FLAGS_APPEND='-Xarch_host -march=ivybridge -Xarch_host -mno-avx2 -Xarch_host -mno-fma -Xarch_host -mno-fma4'
cd /src/c
host=(-O3 -march=ivybridge -mno-avx2 -mno-fma -mno-fma4)
g++ "${host[@]}" -std=c++17 -D__HIP_PLATFORM_AMD__ -I/opt/rocm/include -I/usr/include/libdrm -c hip_lab_gtt.cpp -o hip_lab_gtt.o
/opt/rocm/bin/hipcc -O3 -std=c++17 -x hip --offload-arch=gfx906 -fPIE -DCOLI_HIP_NO_WMMA -DCOLI_HIP_GFX906_KVH -DCOLI_LAB_HIP_GTT -c cuda_chain.cu -o cuda_chain.o
gcc "${host[@]}" -fopenmp -pthread -DCOLI_CUDA -DCOLI_LAB_HIP_GTT qwen38.c qwen36_tier.o backend_cuda.o cuda_chain.o cu_xb.o cu_tier.o hip_lab_gtt.o -o qwen38 -lm -L/opt/rocm/lib -Wl,-rpath,/opt/rocm/lib -lamdhip64 -ldrm_amdgpu -lstdc++
ldd qwen38 > /out/ldd.txt
if grep -E 'lib(vulkan|cuda\.so|cudart)|not found' /out/ldd.txt; then exit 4; fi
sha256sum qwen38 *.o > /out/build.sha256
