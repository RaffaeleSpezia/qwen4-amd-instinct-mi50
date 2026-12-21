#!/bin/bash
set -euo pipefail
cd /src/c
g++ -O2 -march=ivybridge -mno-avx2 -mno-fma -mno-fma4 -std=c++17 -D__HIP_PLATFORM_AMD__ -I/opt/rocm/include -I. /port/kv-fixture.cpp -L/opt/rocm/lib -Wl,-rpath,/opt/rocm/lib -lamdhip64 -o /out/kv-fixture
/out/kv-fixture 2>&1 | tee /out/kv-fixture.log
