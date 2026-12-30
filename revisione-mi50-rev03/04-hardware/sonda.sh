#!/usr/bin/env bash
# MI50-REV03 · banda RAM->VRAM e VRAM->RAM per nodo NUMA della memoria (CPU sempre sul nodo 0, core 1). Uso: sonda.sh <etichetta>
set -euo pipefail
cd "$(dirname "$0")"
gpu=$(readlink -f /dev/dri/by-path/pci-0000:05:00.0-render)
exec 9< ~/ai-provider/state/mi50.lock; flock -n 9
test -z "$(fuser "$gpu" 2>/dev/null || true)"
for variante in driver importate; do for n in 0 1; do
    extra=(); [ $variante = importate ] && extra=(-e LAB_PROBE_IMPORTED=1)
    docker run --rm --name fable-rev03-sonda --network none --read-only --device "$gpu" \
      --group-add "$(stat -c %g "$gpu")" --user "$(id -u):$(id -g)" --cpuset-cpus 1 --cpuset-mems "$n" \
      --memory 1g --memory-swap 1g --ulimit memlock=134217728:134217728 --tmpfs /tmp:rw,size=32m -e HOME=/tmp "${extra[@]}" \
      -e VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.json -v "$PWD/bus2:/misura:ro" \
      collaudo-ai:mesa-26.3.2 /misura > "bus2-$1-$variante-$n.log" 2>&1 || echo "rc=$? $variante $n"
done; done
