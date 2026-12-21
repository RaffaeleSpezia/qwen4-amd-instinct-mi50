#!/bin/bash
set -euo pipefail
cd /src/c
gcc -O3 -march=ivybridge -mno-avx2 -mno-fma -mno-fma4 -fopenmp -pthread -DCOLI_CUDA -DCOLI_LAB_HIP_GTT qwen38.c qwen36_tier.o backend_cuda.o cuda_chain.o cu_xb.o cu_tier.o hip_lab_gtt.o -o qwen38 -lm -L/opt/rocm/lib -Wl,-rpath,/opt/rocm/lib -lamdhip64 -ldrm_amdgpu -lstdc++
ldd qwen38 > /out/ldd.txt
if grep -E 'lib(vulkan|cuda\.so|cudart)|not found' /out/ldd.txt; then exit 4; fi
sha256sum qwen38 *.o > /out/build.sha256
