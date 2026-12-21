#!/bin/bash
set -euo pipefail
export PATH="/opt/rocm/bin:/opt/rocm/llvm/bin:$PATH"
export HIPCC_COMPILE_FLAGS_APPEND='-Xarch_host -march=ivybridge -Xarch_host -mno-avx2 -Xarch_host -mno-fma -Xarch_host -mno-fma4'
export SOURCE_DATE_EPOCH=$(date -u -d '2026-12-20 23:54:36 UTC' +%s)
cd /src/c
make -j1 HIP=1 VK=0 CUDA=0 HIP_ARCH=gfx906 ARCH=ivybridge ROCM_HOME=/opt/rocm 'EXTRA_CFLAGS=-mno-avx2 -mno-fma -mno-fma4' backend_cuda.o
