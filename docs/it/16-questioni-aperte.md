# Passo 16 — Questioni aperte e riscontri esterni

Il lavoro si è fermato con un modello corretto nei calcoli, veloce, e con un
italiano **ancora imperfetto**. Questa pagina elenca cosa resta da fare, e
riporta le prove raccolte **fuori** da questa macchina, che collocano il problema
linguistico oltre la MI50.

## Riscontri indipendenti: non è un problema della MI50

Il 7 dicembre un utente ha pubblicato un confronto specifico per l'italiano su
hardware e motore completamente diversi: **RTX 5080**, motore **Strata**, Qwen4
Unsloth **UD-Q8_K_XL**, thinking attivo, temperatura 1, top-p 0,95, top-k 20.

- Su sei consegne italiane sono comparsi **caratteri asiatici nella risposta
  finale in 6 casi su 30** senza istruzione di lingua, e in **10 su 30**
  chiedendo espressamente l'italiano. La differenza fra i due gruppi è
  **compatibile con il caso** — cioè chiedere l'italiano non ha dimostrabilmente
  aiutato.
- In una prova a temperatura 0,5, nella frase «l'厚度 cresce» compare la parola
  cinese per «spessore».

Nella stessa discussione, chi ha provato giapponese e cinese riferisce intrusioni
**anche col checkpoint ufficiale BF16 e con decodifica greedy**. Spostare la
tabella PLE fra RAM e GPU, o cambiare lo stato di MTP, lascia il problema
osservabile nelle configurazioni confrontate.

Sul Qwen4 di partenza sono stati segnalati inserimenti di parole straniere anche
in risposte **tedesche**, con più motori e precisioni fino a FP8.

Un esperimento indipendente riporta, su un gruppo che comprende italiano e altre
sette lingue europee, **5 risposte con intrusioni su 13** col modello di partenza
e **0 su 14** con un adattatore multilingue.

**Conclusione:** le intrusioni di lingua di Qwen4 sono documentate su hardware
diverso, motori diversi, precisioni diverse (fino a BF16 e FP8) e con decodifica
greedy. **Non sono un difetto della MI50, né del backend Vulkan, né
dell'abliterazione SC117.** L'errore numerico del passo 10 era un *secondo*
problema, sovrapposto, che aggravava un difetto preesistente del modello.

Resta aperta la causa specifica delle **forme friulane** osservate qui, che è un
fenomeno più particolare delle generiche intrusioni inglesi o cinesi.

- [Confronto italiano sulla pagina di Qwen](https://huggingface.co/Qwen/Qwen4-35B-A3B/discussions/45)
- [Testimonianza nel forum Qwen_AI](https://www.reddit.com/r/Qwen_AI/comments/1ydgqw3/qwen38_27b_qwen4_35b_glitches_in_nonenglish/)
- [Misure indipendenti nel repository Qwen](https://github.com/QwenLM/Qwen4/issues/15)

## Un possibile rimedio non provato: l'adattatore sulla testa del vocabolario

Esiste un adattatore comunitario (LoRA) che **modifica la proiezione finale del
vocabolario** (`lm_head`) per attenuare le parole straniere in un contesto
monolingue.

- Nel confronto pubblicato dai suoi autori su un altro runtime (Basalt NVFP4), le
  risposte italiane con intrusioni inglesi sono passate da **5/33 a 2/33** e i
  caratteri cinesi da **17 a zero**.
- Nel gruppo europeo citato sopra: da 5/13 a 0/14.

**Non è stato applicato nelle prove locali.** E ci sono due riserve esplicite:

1. L'obiettivo pubblicato dell'adattatore è **ridurre le intrusioni di parole
   straniere**, che è un problema **diverso** dall'errore semantico fra due
   espressioni italiane («entro venerdì» contro «non prima di venerdì»). La
   metrica che gli autori usano conta le intrusioni e **lascia aperta la
   comprensione della frase**.
2. È una correzione sperimentale su un altro runtime.

Sarebbe comunque una prova separata interessante sullo SC117.

- [Adattatore multilingue](https://huggingface.co/LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA)
- [Confronto italiano dell'adattatore v3.0](https://huggingface.co/pierpaolo/Qwen4-35B-A3B-NVFP4-mlfix-v3.0-Basalt)

## I controlli ancora da fare

### 1. Separare il contributo dei pesi da quello del runtime

Confrontare in isolamento **SC117** con il **Q4 Unsloth** derivato dal checkpoint
Qwen originale, a parità di backend, microbatch, prompt e sampler.

Lo shard 2 e il proiettore visivo **coincidono già** (passo 2). Per il confronto
completo serve il primo shard Unsloth, circa **23,66 GB**.

Questo confronto ha senso perché, **dopo** la verifica della correzione Vulkan,
resta un errore linguistico da spiegare — e il passo 14 ha dimostrato che non è
più il runtime. È la verifica che distinguerebbe *abliterazione/quantizzazione* da
*modello originale*.

[File Q4 Unsloth](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/85a51187d937d87d799be9a10fa30732ee31432c/UD-Q4_K_M)

### 2. Sensibilità del runtime al microbatch, sui carichi lunghi

Concluso: il confronto a microbatch 1 sugli stessi token, e la verifica del
magazzino sul profilo corretto a microbatch 32.

**Aperto:** l'effetto dell'opzione `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT` sulle
**prestazioni dei carichi lunghi**. La disattivazione del percorso intero ha un
costo che su una risposta breve non si è visto (è stata anzi più veloce), ma su
un prefill da 128k token potrebbe pesare.

Nota: esiste una segnalazione pubblica sulla sensibilità al microbatch che
comprende osservazioni anche su Vulkan, con hardware diverso dalla MI50.

[Segnalazione sul microbatch](https://github.com/ggml-org/llama.cpp/issues/33751) ·
[Supporto iniziale Qwen4](https://github.com/ggml-org/llama.cpp/pull/33626) ·
[Correzione MTP](https://github.com/ggml-org/llama.cpp/pull/33778)

### 3. Il multilinguismo dentro OpenCode

Ripetere in sessioni nuove con richieste italiane, cambi di lingua spontanei e
traduzioni esplicite. Per accettare una modifica vanno osservati **insieme**
correttezza linguistica, significato e uso degli strumenti.

La corrispondenza dei token verificata al passo 2 riguarda richieste **solo
testuali** e un primo turno con gli schemi degli strumenti. Restano da verificare
conversazioni con **immagini** e **più turni di chiamate reali**.

### 4. Il confronto Q4 contro Q5

Il Q5 è stato scaricato e verificato, ma le prove Q5 si sono fermate prima di
completare la generazione (passo 5). **Manca quindi qualunque confronto di
velocità o qualità Q4/Q5 a parità di configurazione.**

Un dato parziale esiste: su Q5 i pesi dei **selettori** degli strati 8, 20 e 33
sono risultati **identici byte per byte** alla versione di riferimento. Rimane
aperto se l'abliterazione di *altri* pesi cambi quali esperti vengono scelti su un
prompt reale.

### 5. La parte visiva

Mai valutata. Il proiettore `mmproj-BF16.gguf` è scaricato e verificato, ed è
tenuto sul lato CPU. Il catalogo lo dichiara: *«Parte visiva non valutata»*.

### 6. L'esito semantico di ROCm su IT05

Il tentativo è morto con un segfault in rocBLAS (passo 14). Resta aperto se il
backend HIP, su quel caso, avrebbe scritto «entro venerdì» o la formulazione
corretta.

### 7. La finestra piena

Il milione di token è la finestra **effettivamente configurata**, non misurata. Il
prompt più lungo provato (131.072 token) ne occupava circa il **12,5%**; quello
del passo 7 (15.940 token) circa **l'1,5%**. Restano da misurare la finestra
piena, le chiamate agli strumenti e l'inferenza su immagini.

## Un confronto di velocità da prendere con le molle

Unsloth pubblica **95 token/s di generazione con 8 GB di VRAM e la cache GPU degli
esperti MoE**, contro 53 nella stessa tabella con decodifica ordinaria. La tabella
**non specifica il modello di GPU né la quantizzazione** di quella misura. La
prova in Q3 da 170,6 token/s nello stesso documento è su una **NVIDIA B200**.

Sulla MI50 sono stati misurati pesi Q4, backend Vulkan e contesto configurato di
1.048.576 token. **Non sono numeri confrontabili.**

[Prove Unsloth](https://unsloth.ai/docs/models/qwen4)
