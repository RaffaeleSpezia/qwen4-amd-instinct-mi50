#!/usr/bin/env bash
set -euo pipefail
: "${TILE:?restored vulkan-ordine-tile checkout}" "${OUT:?directory used to build the service shaders}" "${SDK:?Vulkan SDK}"
here=$(cd "$(dirname "$0")" && pwd)
src=$(realpath "$TILE/c/shaders"); out=$(realpath "$OUT"); compiler="$(realpath "$SDK")/bin/glslc"
patch --batch --fuzz=0 -s -o "$out/wave.comp" "$src/chain_moe.comp" "$here/wave32.patch"
"$compiler" --target-env=vulkan1.2 -DCOLI_FLASH_TILE_DOWN_ORDER -I"$src" "$out/wave.comp" -o "$out/wave.spv"
(cd "$out" && sha256sum -c <<'HASH'
4871569522ee579b00fa38b194c5379860c84679f4fea0da731c5cd157466a4f  tile-down.spv
8935e15aef39d21ca377d172e5c0d4e49aaf966e0e6cd50018fe626f8aab8c62  wave.spv
HASH
)
