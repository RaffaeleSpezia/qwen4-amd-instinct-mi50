# Appendice — MI50 e driver Mesa: cosa vale anche per altri modelli

> **Questa pagina è separata dalla storia di Qwen4.** Il resto del repository
> parla di un solo modello, Qwen4-35B-A3B, sulla MI50. Questa appendice
> raccoglie quello che la stessa indagine ha scoperto sulla **scheda e sul
> driver** e che serve a **qualunque** modello usato con llama.cpp su Vulkan
> con una scheda gfx906 (Instinct MI50/MI60, Radeon VII, Radeon Pro VII). I
> risultati di altri due modelli sono riportati solo come esempio.

🇬🇧 *English: [../en/APPENDIX-MI50-OTHER-MODELS.md](../en/APPENDIX-MI50-OTHER-MODELS.md)*

## 1. Con pesi IQ4 su Vulkan e Mesa 24.x i risultati possono essere sbagliati

`test-backend-ops` di llama.cpp confronta ogni operazione fatta sulla GPU con
la stessa fatta sul processore. È stato lanciato su `MUL_MAT` e
`MUL_MAT_ID`, le moltiplicazioni di matrici degli strati normali e degli
esperti (MoE), per tre formati di quantizzazione:

| Mesa RADV | prodotto intero | IQ4_XS | IQ4_NL | Q5_K | superati |
|---|---|---|---|---|---:|
| 24.2.8 | acceso (predefinito) | ❌ 73 errori | ❌ 38 | ✅ | 148 / 259 |
| 24.2.8 | spento (`GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`) | ✅ | ❌ **38** | ✅ | 221 / 259 |
| 26.3.2 | acceso | ✅ | ✅ | ✅ | **259 / 259** |
| 26.3.2 | spento | ✅ | ✅ | ✅ | **259 / 259** |

Gli errori non sono piccoli: l'errore normalizzato vale circa 1, cioè il
risultato non ha niente a che vedere con quello giusto.

Cosa vuol dire per qualunque modello:
- pesi **IQ4_XS**, frequenti nelle quantizzazioni "UD" e con imatrix:
  sbagliati con Mesa 24.2.8, a meno di spegnere il prodotto intero;
- pesi **IQ4_NL**: sbagliati con Mesa 24.2.8 **anche con il prodotto intero
  spento**. La variabile d'ambiente **non** li protegge;
- **Q5_K**: corretti;
- **Mesa ≥ 25.2.8 è corretto.** Il bug è stato corretto fra la 24.2.8 e la
  25.2.8. Verificato su 25.2.8, 26.3.1 e 26.3.2 (Passo 18).

Gli altri formati (Q4_K, Q6_K, Q8_0…) qui **non** sono stati provati.
Lanciare lo stesso comando sulla propria installazione richiede un minuto:
vedi §4.

> **Un modello può sembrare a posto e calcolare male.** Con Mesa 24.2.8 uno
> dei due modelli qui sotto (IQ4_NL) ha risposto bene a entrambe le domande
> di prova, eppure `test-backend-ops` mostra che il suo formato di pesi, con
> quel driver, viene calcolato in modo sbagliato. Due risposte giuste non
> sono una prova. Per questo esiste il controllo numerico.

## 2. Esempio: altri due modelli sulla stessa MI50

Le prove sono state fatte sull'host, con i binari di produzione (llama.cpp
`8d60873`, runtime `mi50-vulkan`), confrontando il driver di sistema 24.2.8
con un Mesa 26.3.2 privato. Entrambi i modelli hanno risposto giusto al
magazzino (278) e al negozio (243) con tutti e due i driver. Velocità da
`llama-bench`, 3 ripetizioni, pp512 / tg128, in tok/s:

| Modello | Formato | Mesa 24.2.8 | Mesa 26.3.2 | Differenza |
|---|---|---:|---:|---|
| gemma-4-31B (heretic) | Q5_K_M | 133,3 / 19,5 | 141,8 / **21,4** | lettura +6 %, generazione **+10 %** |
| Inkling-2-Mini | IQ4_NL | 404,3 / 18,9 | 443,0 / **16,7** | lettura +9 %, generazione **−11 %** |

I valori 26.3.2 sono stati misurati due volte, prima e dopo l'installazione
in produzione, e coincidono entro l'1 % circa. Un driver più nuovo quindi non
accelera tutti i modelli: uno ha guadagnato, l'altro ha perso. Per il
modello IQ4_NL vale comunque l'argomento di correttezza del §1, perché con
Mesa 24.2.8 il suo formato è calcolato male.

## 3. Come avere un Mesa recente senza aggiornare tutto il sistema

Il server usa Ubuntu 24.10, fuori supporto, e nessun PPA fornisce un Mesa
recente per quella versione. Aggiornare il sistema avrebbe toccato anche ROCm
e CUDA. Il metodo usato al suo posto vale per qualunque modello:

1. **Compilare solo il driver Vulkan AMD (RADV) dai sorgenti ufficiali.**
   Verificare la firma GPG del pacchetto. Compilare con
   `-Dvulkan-drivers=amd -Dgallium-drivers= -Dllvm=disabled`, così il
   risultato non ha bisogno di LLVM. Mesa 26.3.2 richiede **libdrm ≥
   2.4.133**: compilare anche libdrm 2.4.134 dal suo pacchetto firmato.
2. Copiare tre file in una cartella privata: `libvulkan_radeon.so`,
   `libdrm_amdgpu.so.1`, `libdrm.so.2`. Sono circa 21 MB.
3. Scrivere un manifest ICD che punta a quel `libvulkan_radeon.so` con un
   **percorso assoluto**.
4. Avviare `llama-server` con:
   ```bash
   VK_ICD_FILENAMES=/percorso/radeon_icd.json \
   LD_LIBRARY_PATH=<librerie di llama.cpp>:/percorso/lib  llama-server ...
   ```
   Solo quel processo usa il driver nuovo; il resto del sistema resta su
   quello vecchio.
5. Togliere un eventuale `VK_DRIVER_FILES` ereditato: nei loader Vulkan
   recenti ha la precedenza su `VK_ICD_FILENAMES`.
6. Verificare che sia stato caricato davvero:
   ```bash
   grep libvulkan_radeon /proc/<pid>/maps
   ```
   Il percorso deve essere quello privato.

Due trappole pratiche:
- **Da Mesa 25 il manifest si chiama `radeon_icd.json`**, non più
  `radeon_icd.x86_64.json`. Una `VK_ICD_FILENAMES` rimasta con il nome
  vecchio fa fallire `llama-server` con `invalid device: Vulkan0`, oppure
  fa caricare in silenzio un driver diverso da quello che si crede.
- La libdrm privata stampa `…/libdrm/amdgpu.ids: No such file or
  directory`. È innocuo: quella tabella contiene solo i nomi commerciali
  delle schede.

## 4. Controllare la propria installazione in pochi minuti

La [suite di validazione](../../scripts/validation/LEGGIMI.md) non è legata a
Qwen4. Con qualunque server compatibile OpenAI:

```bash
# numerico: la propria GPU contro il processore, nei formati di quantizzazione usati
test-backend-ops test -b Vulkan0 -o MUL_MAT,MUL_MAT_ID -p "type_a=(iq4_xs|iq4_nl|q4_K|q5_K|q6_K)"

# senso: domande con una sola risposta verificabile + rilevatori di dialetto, loop ed eco
python3 scripts/validation/validate.py --url http://127.0.0.1:8080 --label mio-modello
```

Le domande del livello del senso sono in italiano, con il controllo in
inglese: qui hanno colto il guasto prima dell'inglese. Le risposte attese
non dipendono dal modello.

## 5. Limiti

- Una scheda (MI50, gfx906), un kernel e un sorgente di llama.cpp per
  runtime. Su altre GPU il comportamento può essere diverso.
- Solo tre formati di quantizzazione provati sul piano numerico.
- I due modelli di esempio sono stati controllati con due domande e
  `llama-bench`, non con una valutazione completa della qualità.

Prove: [`evidence/other-models-2026-12-10/`](../../evidence/other-models-2026-12-10/)
(modelli di esempio) ·
[`evidence/validation-2026-12-10/numeric/`](../../evidence/validation-2026-12-10/numeric/)
(`test-backend-ops`).
