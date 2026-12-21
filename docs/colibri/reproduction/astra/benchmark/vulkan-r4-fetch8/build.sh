#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
: "${MIXED:?tree vulkan-stage-misto}" "${SDK:?Vulkan SDK}" "${OUT:?directory containing the objects and shaders from ricette/build-vulkan.sh}"
src=$(realpath "$MIXED/c")
out=$(realpath "$OUT")
sdk=$(realpath "$SDK")
export C_INCLUDE_PATH="$sdk/include"
flags=(-O3 -march=ivybridge -mno-avx2 -mno-fma -mno-fma4 -fopenmp -pthread -D_GNU_SOURCE -DCOLI_VULKAN -DCOLI_LAB_VERIFY_FETCH -DCOLI_LAB_ROWS=4 -I"$src" -I"$src/tests")
fixture=("$here/costo-miss-vulkan.c" "$here/oracolo-attivazioni.c" "$here/oracolo-moe.c")
patch --batch --fuzz=0 -s -o "$out/chain_fetch.comp" "$src/shaders/chain_fetch.comp" "$here/fetch8.patch"
"$sdk/bin/glslc" --target-env=vulkan1.2 "$out/chain_fetch.comp" -o "$out/otto.spv"
"$sdk/bin/glslc" --target-env=vulkan1.2 "$src/shaders/chain_fetch.comp" -o "$out/base.spv"
(cd "$out" && sha256sum -c <<'HASH'
0b786f54bb604ff9b3bcb0175d6a0f4785bb9580c0766c28ec94bfc358a139fd  otto.spv
c0b75aedcbe99132a6c803cfe9697dc1c32de3c23a76c87c3b4ae232dd1e0389  base.spv
HASH
)
patch --batch --fuzz=0 -s -o "$out/vk_chain.c" "$src/vk_chain.c" "$here/vulkan-profilo-stage.patch"
for mode in base prof; do
    file="$src/vk_chain.c"
    extra=()
    if [[ $mode == prof ]]; then file="$out/vk_chain.c"; extra=(-DCOLI_LAB_PROFILE_FETCH); fi
    gcc "${flags[@]}" "${extra[@]}" -c "$file" -o "$out/chain-$mode.o"
    gcc "${flags[@]}" "${extra[@]}" "${fixture[@]}" "$out/chain-$mode.o" "$out/backend_vulkan.o" "$out/vk_tier.o" -lm -ldl -o "$out/fixture-$mode"
done
