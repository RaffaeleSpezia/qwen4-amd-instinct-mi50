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
image=sha256:5e98c65c677a9b1d238e29feb056702cb8bb8f619af046ab14359bb823bc9aec
docker run --rm --pull never --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
  --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,exec,size=512m -v "$MIXED:/src:ro" -v "$OUT:/out" -w /src/c \
  --entrypoint /bin/bash "$image" -ec '
    # Reproduce the original GCC 13 Ivy Bridge object. Refuse a different native ISA.
    test "$(gcc -dumpfullversion)" = 13.3.0
    gcc -march=native -dM -E -x c /dev/null > /tmp/isa
    grep -qw __AVX__ /tmp/isa
    if grep -Eq "__AVX2__|__FMA__|__AVX512" /tmp/isa; then exit 2; fi
    gcc -O3 -march=native -fopenmp -pthread -Wall -Wextra -Wno-unused-parameter -Wno-misleading-indentation -Wno-unused-function -MMD -MP -DCOLI_VULKAN -c backend_vulkan.c -o /out/backend_vulkan.o
  '
echo '008ac56a1fc351b67183d9128951f7bf9ab59d40870a82a84ea68d0dfbe311ad  backend_vulkan.o' | (cd "$OUT" && sha256sum -c)
gcc "${flags[@]}" -c vk_tier.c -o "$OUT/vk_tier.o"
gcc "${flags[@]}" -c vk_chain.c -o "$OUT/vk_chain.o"
gcc "${flags[@]}" qwen38.c "$OUT/backend_vulkan.o" "$OUT/vk_tier.o" "$OUT/vk_chain.o" -lm -ldl -o "$OUT/qwen38"
"$SDK/bin/glslc" -O --target-env=vulkan1.2 -DCOLI_FLASH_STAGE_MIXED -DCOLI_FLASH_STAGE_GATE_ONLY_Q51 "$GATE_UP/c/shaders/chain_flash_q8_stage.comp" -o "$OUT/gate-up.spv"
"$SDK/bin/glslc" --target-env=vulkan1.2 -DCOLI_FLASH_TILE_DOWN_ORDER "$TILE/c/shaders/chain_moe.comp" -o "$OUT/tile-down.spv"
(cd "$OUT" && sha256sum -c <<'HASHES'
a06b8b7a9340dcf5d68ac271c0717cd9fc9b49e0d1bf51e4933428bff23aa932  qwen38
e92213c3df2c9b77390be7c6f805fe795a5963a507a945771711ac0049227008  gate-up.spv
4871569522ee579b00fa38b194c5379860c84679f4fea0da731c5cd157466a4f  tile-down.spv
HASHES
)
