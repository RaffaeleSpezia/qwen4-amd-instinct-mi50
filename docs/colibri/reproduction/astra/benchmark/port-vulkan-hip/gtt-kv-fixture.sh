#!/bin/bash
set -euo pipefail
cd /src/c
g++ -I. -O2 -march=ivybridge -mno-avx2 -mno-fma -mno-fma4 -fopenmp -std=c++17 -DCOLI_CUDA -D__HIP_PLATFORM_AMD__ -I/opt/rocm/include /port/gtt-kv-fixture.cpp backend_cuda.o cuda_chain.o hip_lab_gtt.o -L/opt/rocm/lib -Wl,-rpath,/opt/rocm/lib -lamdhip64 -ldrm_amdgpu -o /out/gtt-kv-fixture
/out/gtt-kv-fixture "$1" | tee /out/gtt-kv-fixture.log
