#!/bin/bash
set -euo pipefail
export PATH="/opt/rocm/bin:/opt/rocm/llvm/bin:$PATH"
export HIPCC_COMPILE_FLAGS_APPEND='-DCOLI_LAB_QSA_GFX906 -Xarch_host -march=ivybridge -Xarch_host -mno-avx2 -Xarch_host -mno-fma -Xarch_host -mno-fma4'
export SOURCE_DATE_EPOCH=$(date -u -d '2026-12-20 23:54:36 UTC' +%s)
cd /src/c
/opt/rocm/bin/hipcc -O3 -std=c++17 -x hip --offload-arch=gfx906 -fPIE -DCOLI_HIP_NO_WMMA -DCOLI_HIP_GFX906_KVH -DCOLI_LAB_HIP_GTT -c cuda_chain.cu -o cuda_chain.o
gcc -O3 -march=ivybridge -mno-avx2 -mno-fma -mno-fma4 -fopenmp -pthread -DCOLI_CUDA -DCOLI_LAB_HIP_GTT qwen38.c qwen36_tier.o backend_cuda.o cuda_chain.o cu_xb.o cu_tier.o hip_lab_gtt.o -o qwen38 -lm -L/opt/rocm/lib -Wl,-rpath,/opt/rocm/lib -lamdhip64 -ldrm_amdgpu -lstdc++
nm -u cuda_chain.o | grep -q lab_gtt_publish
ldd qwen38 > /tmp/linked
if grep -E 'lib(vulkan|cuda[.]so|cudart)|not found' /tmp/linked; then exit 4; fi
