#!/usr/bin/env bash
set -euo pipefail
: "${SRC:?restored vulkan-attivita tree}" "${GLSLC:?SDK glslc}" "${OUT:?build directory}"
root=$(cd "$(dirname "$0")/../fixture/vulkan-q8-dense-float" && pwd)
shaders=$(realpath "$SRC/c/shaders")
mkdir -p "$OUT"
patch --batch --fuzz=0 -o "$OUT/q8.comp" "$shaders/chain_gemv_bd.comp" "$root/q8-act-float.patch"
"$GLSLC" --target-env=vulkan1.2 -DIDOT -I"$shaders" "$shaders/chain_gemv_bd.comp" -o "$OUT/control.spv"
"$GLSLC" --target-env=vulkan1.2 -DIDOT -I"$shaders" "$OUT/q8.comp" -o "$OUT/variant.spv"
(cd "$OUT" && sha256sum -c <<'HASHES'
d42a095e646bbc6589648773c99ce61afe2f30a199ca4d4b7cbae83a55ada9af  control.spv
53377765339045015ac301448f0de63c3eadf58e01c841df3038904b3acec515  variant.spv
HASHES
)
