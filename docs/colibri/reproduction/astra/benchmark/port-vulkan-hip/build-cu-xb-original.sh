#!/bin/bash
set -euo pipefail
export PATH="/opt/rocm/bin:/opt/rocm/llvm/bin:$PATH"
export HIPCC_COMPILE_FLAGS_APPEND='-Xarch_host -march=ivybridge -Xarch_host -mno-avx2 -Xarch_host -mno-fma -Xarch_host -mno-fma4'
export SOURCE_DATE_EPOCH=$(date -u -d '2026-12-20 23:54:36 UTC' +%s)
cd /src/c
echo '9912e0af374b34f93a13b577c7c3451eaa2f442835ef8777e5ea1e2aaaf1e8f8  cuda_bd.cuh' | sha256sum -c
make -j1 HIP=1 VK=0 CUDA=0 HIP_ARCH=gfx906 ARCH=ivybridge ROCM_HOME=/opt/rocm 'EXTRA_CFLAGS=-mno-avx2 -mno-fma -mno-fma4' cu_xb.o
echo '5529b4ebef35fb4402116bd2af1e752370881dc907358750d718c1867265be13  cu_xb.o' | sha256sum -c
cp cu_xb.o cu_xb.original.o
