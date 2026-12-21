#!/bin/bash
set -eu
cd /work
/opt/rocm/bin/hipcc --offload-arch=gfx906 -O3 -std=c++17 -Xarch_host -march=ivybridge -Xarch_host -mno-avx2 -Xarch_host -mno-fma -Xarch_host -mno-fma4 -I/src -x hip fixture.cpp -o fixture
