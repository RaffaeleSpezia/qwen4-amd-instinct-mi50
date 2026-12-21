#!/bin/bash
set -euo pipefail
cd /src/c
flags=(-I. -O2 -march=ivybridge -mno-avx2 -mno-fma -mno-fma4 -fopenmp)
gcc "${flags[@]}" -c /recipe/oracolo-attivazioni.c -Dlab_mv_float=lab_mv -o /out/float.o
gcc "${flags[@]}" -c /recipe/oracolo-moe.c -o /out/quant.o
for oracle in float quant; do
    g++ "${flags[@]}" -std=c++17 -DCOLI_CUDA -D__HIP_PLATFORM_AMD__ -I/opt/rocm/include /port/fixture.cpp "/out/$oracle.o" backend_cuda.o -L/opt/rocm/lib -Wl,-rpath,/opt/rocm/lib -lamdhip64 -lm -o "/out/$oracle"
done
g++ "${flags[@]}" -std=c++17 -DCOLI_CUDA -D__HIP_PLATFORM_AMD__ -I/opt/rocm/include /port/gtt-copy.cpp backend_cuda.o cuda_chain.o hip_lab_gtt.o -L/opt/rocm/lib -Wl,-rpath,/opt/rocm/lib -lamdhip64 -ldrm_amdgpu -o /out/gtt-copy
/out/gtt-copy "$1" | tee /out/gtt.log
export COLI_LAB_Q38_FP_ACT=1 LAB_MOE_LAYOUT=staged LAB_MOE_SOLO_ESITO=1
for shape in q4-q51:12:7:float q4-q8:12:8:quant q5-q8:13:8:quant; do
    IFS=: read -r name gate down oracle <<< "$shape"
    for policy in control service gate-up; do
        export COLI_HIP_FLASH_STAGE=$policy
        export COLI_HIP_FLASH_GEOMETRY=0 COLI_HIP_FLASH_DOWN_ORDER=0
        if [[ $policy == gate-up && $down == 7 ]]; then continue; fi
        tag=$name-$policy
        "/out/$oracle" "/samples/$name" "$gate" "$down" 3 1 "/out/$tag.f32" > "/out/$tag.log" 2>&1
        cmp "/out/$name-control.f32" "/out/$tag.f32"
    done
done
export COLI_HIP_FLASH_STAGE=service COLI_HIP_FLASH_GEOMETRY=1
for order in 0 1; do
    export COLI_HIP_FLASH_DOWN_ORDER=$order
    /out/float /samples/q4-q51 12 7 3 1 /out/tile-$order.f32 > /out/tile-$order.log 2>&1
    cmp /out/q4-q51-control.f32 /out/tile-$order.f32
done
echo 'Three weight layouts, byte canaries, duplicate routes, tile order and GTT A/B/A passed.'
