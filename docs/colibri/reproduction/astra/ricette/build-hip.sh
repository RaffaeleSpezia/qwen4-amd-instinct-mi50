#!/bin/bash
set -euo pipefail
export PATH="/opt/rocm/bin:/opt/rocm/llvm/bin:$PATH"
export ROCM_PATH=/opt/rocm
export HIPCC_COMPILE_FLAGS_APPEND='-Xarch_host -march=ivybridge -Xarch_host -mno-avx2 -Xarch_host -mno-fma -Xarch_host -mno-fma4'
export HOME=/tmp
cd /src/c
hipcc --version
gcc --version | head -1
cat /opt/rocm/.info/version* | head -4 || true
args=(HIP=1 VK=0 CUDA=0 HIP_ARCH=gfx906 ARCH=ivybridge ROCM_HOME=/opt/rocm 'EXTRA_CFLAGS=-mno-avx2 -mno-fma -mno-fma4')
make -Bn "${args[@]}" qwen38 > /out/piano-make.txt
grep -q -- '--offload-arch=gfx906' /out/piano-make.txt
grep -q -- '-DCOLI_HIP_NO_WMMA' /out/piano-make.txt
if grep -qE -- '-march=native|-mavx2|-mfma([[:space:]]|$)|-DCOLI_VULKAN' /out/piano-make.txt; then exit 3; fi
make -j1 "${args[@]}" qwen38
readelf -d ./qwen38 > /out/elf.txt
ldd ./qwen38 > /out/ldd.txt
grep -q libamdhip64 /out/ldd.txt
if grep -E 'lib(vulkan|cuda\.so|cudart)|not found' /out/ldd.txt; then exit 4; fi
sha256sum ./qwen38 backend_cuda.o cuda_chain.o cu_xb.o cu_tier.o > /out/build.sha256
