#!/usr/bin/env bash
# Input trees restored using series.json in independent checkouts. SDK includes Vulkan headers and glslc.
set -euo pipefail
: "${MIXED:?vulkan-stage-misto tree}" "${GATE_UP:?stage-gu tree}" "${TILE:?ordine-tile tree}" "${SDK:?Vulkan SDK}" "${OUT:?empty build directory}"
MIXED=$(realpath "$MIXED")
GATE_UP=$(realpath "$GATE_UP")
TILE=$(realpath "$TILE")
mkdir -p "$OUT"
OUT=$(realpath "$OUT")
export C_INCLUDE_PATH="$SDK/include"
export SOURCE_DATE_EPOCH=$(date -u -d '2026-12-20 14:44:42 UTC' +%s)
cd "$MIXED/c"
flags=(-O3 -march=ivybridge -mno-avx2 -mno-fma -mno-fma4 -fopenmp -pthread -DCOLI_VULKAN)
# Archived link reused the baseline backend and tier objects. Rebuild them from source here.
gcc "${flags[@]}" -c backend_vulkan.c -o "$OUT/backend_vulkan.o"
gcc "${flags[@]}" -c vk_tier.c -o "$OUT/vk_tier.o"
gcc "${flags[@]}" -c vk_chain.c -o "$OUT/vk_chain.o"
gcc "${flags[@]}" qwen38.c "$OUT/backend_vulkan.o" "$OUT/vk_tier.o" "$OUT/vk_chain.o" -lm -ldl -o "$OUT/qwen38"
"$SDK/bin/glslc" -O --target-env=vulkan1.2 -DCOLI_FLASH_STAGE_MIXED -DCOLI_FLASH_STAGE_GATE_ONLY_Q51 "$GATE_UP/c/shaders/chain_flash_q8_stage.comp" -o "$OUT/gate-up.spv"
"$SDK/bin/glslc" --target-env=vulkan1.2 -DCOLI_FLASH_TILE_DOWN_ORDER "$TILE/c/shaders/chain_moe.comp" -o "$OUT/tile-down.spv"
(cd "$OUT" && sha256sum qwen38 gate-up.spv tile-down.spv)
