#!/usr/bin/env bash
# Rebuild the two routed staging shaders in a private temporary directory.
set -euo pipefail

patch_dir=$(cd "$(dirname "$0")" && pwd)
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
cd "$scratch"
git init -q
git apply "$patch_dir/base-shader-misto.diff"
flags=(-O --target-env=vulkan1.2 -DCOLI_FLASH_STAGE_MIXED)
shader=c/shaders/chain_flash_q8_stage.comp
"${GLSLC:-glslc}" "${flags[@]}" "$shader" -o completo.spv
git apply "$patch_dir/gate-up-q51.diff"
"${GLSLC:-glslc}" "${flags[@]}" -DCOLI_FLASH_STAGE_GATE_ONLY_Q51 "$shader" -o gate-up.spv
sha256sum --check <<'HASHES'
e194f417738dd346c0d73e2316f7796248f68cca3b262a91ecf2bdc0c5ac5d47  completo.spv
e92213c3df2c9b77390be7c6f805fe795a5963a507a945771711ac0049227008  gate-up.spv
HASHES
