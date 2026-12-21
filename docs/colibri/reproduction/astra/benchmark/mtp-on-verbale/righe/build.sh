#!/bin/bash
set -euo pipefail
export PATH="/opt/rocm/bin:/opt/rocm/llvm/bin:$PATH"
export HIPCC_COMPILE_FLAGS_APPEND='-Xarch_host -march=ivybridge -Xarch_host -mno-avx2 -Xarch_host -mno-fma -Xarch_host -mno-fma4'
export SOURCE_DATE_EPOCH=$(date -u -d '2026-12-20 23:54:36 UTC' +%s)
cd /src/c
make -j1 HIP=1 VK=0 CUDA=0 HIP_ARCH=gfx906 ARCH=ivybridge ROCM_HOME=/opt/rocm 'EXTRA_CFLAGS=-mno-avx2 -mno-fma -mno-fma4' backend_cuda.o
gcc -O3 -march=ivybridge -mno-avx2 -mno-fma -mno-fma4 -fopenmp -pthread -DCOLI_CUDA -DCOLI_LAB_HIP_GTT qwen38.c qwen36_tier.o backend_cuda.o cuda_chain.o cu_xb.o cu_tier.o hip_lab_gtt.o -o qwen38 -lm -L/opt/rocm/lib -Wl,-rpath,/opt/rocm/lib -lamdhip64 -ldrm_amdgpu -lstdc++
