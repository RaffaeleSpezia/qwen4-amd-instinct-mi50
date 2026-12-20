#!/usr/bin/env bash
# Rebuild the shader from the original commit without changing the source checkout.
set -euo pipefail
src=${1:?Indicare il checkout upstream di Colibri}
patch=${2:?Indicare la patch ordine-down.diff}
patch=$(realpath "$patch")
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
base=3f367b9bd0b426db1856948c0df94219e1b1a0b7
git -C "$src" archive "$base" c/shaders | tar -xf - -C "$scratch"
cd "$scratch"
git apply "$patch"
shader=c/shaders/chain_moe.comp
"${GLSLC:-glslc}" --target-env=vulkan1.2 "$shader" -o controllo.spv
"${GLSLC:-glslc}" --target-env=vulkan1.2 -DCOLI_FLASH_TILE_DOWN_ORDER "$shader" -o ordine-down.spv
sha256sum --check <<'HASHES'
bccd2cbb234a687c433b86960eb2cc5214c97f06fd4f78bd7175a74dd25f403f  controllo.spv
4871569522ee579b00fa38b194c5379860c84679f4fea0da731c5cd157466a4f  ordine-down.spv
HASHES
