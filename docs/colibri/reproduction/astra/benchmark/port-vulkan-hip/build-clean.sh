#!/bin/bash
set -euo pipefail
export PATH="/opt/rocm/bin:/opt/rocm/llvm/bin:$PATH"
export HIPCC_COMPILE_FLAGS_APPEND='-Xarch_host -march=ivybridge -Xarch_host -mno-avx2 -Xarch_host -mno-fma -Xarch_host -mno-fma4'
export SOURCE_DATE_EPOCH=$(date -u -d '2026-12-20 23:54:36 UTC' +%s)
cd /src/c
make -j1 HIP=1 VK=0 CUDA=0 HIP_ARCH=gfx906 ARCH=ivybridge ROCM_HOME=/opt/rocm 'EXTRA_CFLAGS=-mno-avx2 -mno-fma -mno-fma4' backend_cuda.o qwen36_tier.o
echo '5529b4ebef35fb4402116bd2af1e752370881dc907358750d718c1867265be13  cu_xb.original.o' | sha256sum -c
cp cu_xb.original.o cu_xb.o
host=(-O3 -march=ivybridge -mno-avx2 -mno-fma -mno-fma4)
gcc "${host[@]}" -fopenmp -pthread -DCOLI_CUDA -c cu_tier.c -o cu_tier.o
g++ "${host[@]}" -std=c++17 -D__HIP_PLATFORM_AMD__ -I/opt/rocm/include -I/usr/include/libdrm -c hip_lab_gtt.cpp -o hip_lab_gtt.o
bash /work/relink.sh
