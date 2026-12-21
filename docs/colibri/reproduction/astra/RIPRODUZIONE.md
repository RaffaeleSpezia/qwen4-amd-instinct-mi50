# Build e controllo numerico · Build and numerical replay

I comandi seguenti partono dalla cartella che contiene questo documento. Usare un clone della revisione upstream registrata in `series.json`. Le immagini identificate dal digest sono quelle del laboratorio. La disponibilità degli stessi toolchain su una macchina esterna rimane da verificare. Per l'uso dei due profili leggere MANUALE.md.

These commands start in the directory containing this guide. UPSTREAM is a clone containing the revision in series.json. WORK is an empty build directory. Use the original local toolchain images or independently provision equivalent dependencies. The recorded digests identify the tested lab images. The builds use GCC 13.3 and 14.2 for Vulkan, ROCm for gfx906 for HIP, and an Ivy Bridge host. No compilation command requires a GPU.

```bash
export WORK UPSTREAM SDK
for v in vulkan-stage-misto vulkan-stage-gu vulkan-ordine-tile hip-uscita vulkan-attivita; do
    python3 ricette/ripristina-serie.py "$v" "$UPSTREAM" "$WORK/$v"
done
MIXED="$WORK/vulkan-stage-misto" GATE_UP="$WORK/vulkan-stage-gu" TILE="$WORK/vulkan-ordine-tile" OUT="$WORK/vk-out" bash ricette/build-vulkan.sh
mkdir -p "$WORK/hip-out"
docker run --rm --pull never --network none --read-only --cap-drop ALL \
    --security-opt no-new-privileges --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,exec,size=3g \
    -e HOME=/tmp -v "$WORK/hip-uscita:/src" -v "$PWD/ricette:/recipe:ro" -v "$WORK/hip-out:/out" \
    --entrypoint /bin/bash sha256:cf58147b4467a7ae65b3023b4ca1c9b99fb1b69d1ac431d6260b317e49e184cd /recipe/build-hip-proiezione.sh
SRC="$WORK/vulkan-attivita" GLSLC="$SDK/bin/glslc" OUT="$WORK/q8" bash ricette/build-q8-fixture.sh
```

Per ricalcolare i risultati dalle tracce originali servono Python 3.11 e NumPy. TOKENIZER è il tokenizer originale, SHARD2 è il secondo GGUF ai relativi hash di pesi.json. La prima verifica conta gli intervalli del testo visibile sui cinque prompt. La seconda confronta le scelte del router e tutti i logit. La terza ricalcola su CPU la proiezione finale e il mixer del primo layer usando le attivazioni di ciascun backend.

```bash
python3 ricette/punteggio.py "$TOKENIZER"
python3 ricette/confronto-fixture.py fixture/hip fixture/vulkan fixture/vulkan-q8-dense-float "$WORK/routing.json"
OPENBLAS_NUM_THREADS=1 python3 ricette/oracolo-gemv.py --gguf "$SHARD2" --tools "$UPSTREAM/c/tools" \
    --vulkan fixture/vulkan-q8-dense-float --hip fixture/hip --epsilon 1e-6 --output "$WORK/cpu.json"
```

The numerical fixture forces 15 prefill positions and one decode position. Its two logit rows cover the entire vocabulary. The experimental shader retains Q8_0 dense weights and uses float input activations. It changes the archived Vulkan reference, so the historical strict identity check records a failure as expected. All 768 top-10 expert sets match HIP in this sample. Relative decode-logit L2 drops from 3.366% to 0.1693%. Numerical agreement on this fixture establishes neither free-generation accuracy nor throughput. The meeting-minutes counterexample remains open.

Per il comando GPU originario consultare ricette/vulkan-q8-tf-run.json. I parametri MOUNT indicano ingressi locali espliciti, compresi runner osservatore Vulkan, alberi shader, memoria temporanea, mappa di utilizzo, pesi, shader variante e lock condiviso con il servizio. Il banco richiede i pesi caricabili con la struttura del pack originale. Il lock resta acquisito dal processo per tutta la prova. I binari di produzione e quelli strumentati hanno impronte distinte.

**Condizioni aperte per il confronto di velocità.** MTP disattivata, KV FP16 in RAM, stesso contesto e pesi. I log delle due fixture originali riportano 5.875 residenti in HBM per HIP e un budget di 8.664 per Vulkan, con 8.632 residenti al campionamento. Il parametro comune di 26 GiB viene contabilizzato in momenti diversi. Prima del confronto su testo libero occorre verificare posti, byte, elenco effettivo e stato iniziale nelle due esecuzioni. Le misure a token imposti non sono velocità visibile. La mappa MTP attiva del profilo operativo è distinta.

The parser in the archived benchmark accepted the minutes structurally. Human comparison against the supplied source found an invented change of venue. Keep this failure when reporting correctness. Flash start also requires the existing host-pages helper to be ready after a reboot. The manual launcher checks it before allocation.
