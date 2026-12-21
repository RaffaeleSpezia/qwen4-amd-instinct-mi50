#!/bin/bash
set -euo pipefail
export COLI_LAB_Q38_FP_ACT=1 COLI_HIP_FLASH_STAGE=service COLI_HIP_FLASH_GEOMETRY=1 COLI_HIP_FLASH_DOWN_ORDER=1 LAB_MOE_LAYOUT=staged LAB_MOE_SOLO_ESITO=1
for shape in q4-q51:float:12:7 q4-q8:quant:12:8 q5-q8:quant:13:8; do
    IFS=: read -r name oracle tg td <<< "$shape"
    /opt/rocm/bin/rocprofv3 --kernel-trace --output-format csv -d "/out/prof-$name" -- "/out/$oracle" "/samples/$name" "$tg" "$td" 3 1 "/out/prof-$name.f32"
done
