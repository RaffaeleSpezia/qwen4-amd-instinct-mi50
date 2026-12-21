#!/usr/bin/env bash
set -euo pipefail
: "${MIXED:?restored mixed tree with service SPIR-V files}" "${OUT:?build directory}" "${SAMPLES:?output of prepare-frame.py}" "${GPU_RENDER:?MI50 render device}" "${MI50_LOCK:?existing shared device lock}" "${RESULTS:?new results directory}"
test -f "$MI50_LOCK"
exec 9<"$MI50_LOCK"
flock -n -x 9
render=$(realpath "$GPU_RENDER"); out=$(realpath "$OUT"); inputs=$(realpath "$SAMPLES"); mixed=$(realpath "$MIXED")
if fuser "$render" >/dev/null 2>&1; then exit 2; fi
image=sha256:5e98c65c677a9b1d238e29feb056702cb8bb8f619af046ab14359bb823bc9aec
for arm in prof-base base otto prof-otto; do
    mkdir -p "$RESULTS"; folder="$(realpath "$RESULTS")/$arm"; mkdir "$folder"
    prog=base; shader=base; opts=()
    if [[ $arm == prof-* ]]; then prog=prof; opts+=(-e COLI_VK_CHAIN_PROF=2); fi
    if [[ $arm == *otto ]]; then shader=otto; fi
    docker run --rm --pull never --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
      --cpuset-cpus "${CPUSET:-9,10}" --memory 3g --memory-swap 3g --user "$(id -u):$(id -g)" --group-add "$(stat -c %g "$render")" \
      --device "$render" --tmpfs /tmp:rw,size=192m --entrypoint /prova -w /src/c -e HOME=/tmp \
      -e VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.json -e COLI_VK_STAGED=1 -e COLI_VK_SECOND_HBM_HEAP=1 \
      -e COLI_VK_UP_IMPORT=0 -e COLI_VK_HOST_POOL_IMPORT=0 -e COLI_FLASH_MOE_GEOMETRY=16/2/32 -e COLI_FLASH_DECODE_STAGE=q8-q51 \
      -e COLI_LAB_VERIFY_GATE_ONLY=1 "${opts[@]}" -v "$out/fixture-$prog:/prova:ro" -v "$mixed:/src:ro" \
      -v "$inputs:/samples:ro" -v "$folder:/out" -v "$out/gate-up.spv:/src/c/shaders/chain_flash_mixed_stage.spv:ro" \
      -v "$out/tile-down.spv:/src/c/shaders/chain_moe.spv:ro" -v "$out/$shader.spv:/src/c/shaders/chain_fetch.spv:ro" \
      "$image" 12 7 q4-q51 > "$folder/gpu.log" 2>&1
    for cold in 0 4; do
        digest=$(sha256sum "$folder/q4-q51-$cold.f32")
        test "${digest%% *}" = 146336d7c92ff654a6be2fcb6e29a48966c5da683b88191238ebf329cb5e924f
    done
    grep -q 'copied_parts=8 payload=7372800 expected=7372800' "$folder/gpu.log"
done
