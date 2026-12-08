# Passo 0 — Hardware, sistema e vincoli di partenza

Questo è il punto di partenza di tutto il lavoro: la macchina su cui Qwen4 doveva
girare e i vincoli che Lele ha fissato prima di accendere qualsiasi cosa. Chi vuole
ripetere il lavoro su una MI50 deve confrontare questa pagina con la propria
macchina, perché diverse conclusioni dei passi successivi dipendono da due dettagli
specifici: **la CPU non ha AVX2** e **la scheda è una Vega 20 con driver RADV**.

## La macchina

| Componente | Valore |
|---|---|
| GPU | AMD Instinct MI50 32 GiB, Vega 20, `gfx906` (PCI `1002:66a1`) |
| CPU | 2 × Intel Xeon E5-2620 v2 @ 2,10 GHz — 6 core/socket, 24 thread totali |
| Estensioni CPU | AVX e F16C sì, **AVX2 e FMA no** |
| NUMA | 2 nodi; la GPU è sul nodo 0 |
| RAM | 168 GiB (164 GiB disponibili prima delle prove) |
| Collegamento | PCIe 3.0 ×16 (8 GT/s) verso l'host |
| Secondo acceleratore | NVIDIA Tesla M40 (usata da altri modelli, non da Qwen4) |
| Disco dei modelli | `/mnt/raid0` su `md0`, 715 GiB |

L'assenza di AVX2 ha una conseguenza pratica immediata: **i binari llama.cpp
precompilati non si possono usare**. Tutte le distribuzioni comuni e i fork per
gfx906 (per esempio `strata-gfx906`) sono compilati con AVX2 come linea di base e
su questi Xeon non partono. Ogni build di questo progetto è quindi locale, con
`-DGGML_AVX=ON -DGGML_AVX2=OFF -DGGML_FMA=OFF -DGGML_F16C=ON`.

## Il sistema

| Elemento | Versione |
|---|---|
| Sistema operativo | Ubuntu 24.10 |
| Kernel | `6.11.0-29-generic` |
| Mesa / RADV | `mesa-vulkan-drivers` 24.2.8-1ubuntu1~24.10.1 |
| Loader Vulkan | `libvulkan1` 1.3.290.0-1 |
| Vulkan SDK per la compilazione | 1.4.363.0 (albero separato in `/mnt/lab/ai-provider-build/`) |
| ROCm sull'host | 6.1.0-82 |
| ROCm 7.2 | solo in container Docker (`local/rocm72-gfx906:1`): immagine ufficiale AMD + kernel rocBLAS gfx906 presi dal pacchetto ufficiale 6.3.3 |
| ROCm 6.3.3 | secondo container, costruito durante questo lavoro |

La scelta di tenere ROCm 7.2 e 6.3.3 **dentro container** è deliberata: l'host
resta su 6.1, che è la versione che serve la produzione preesistente, e un
esperimento sbagliato non può rompere i modelli già in servizio.

## Il backend Vulkan su gfx906 richiede due correzioni *prima* di Qwen4

Questo è un debito tecnico accumulato nelle settimane precedenti e va saputo,
perché senza queste due patch il backend Vulkan su Vega/RADV produce numeri
sbagliati su qualunque modello che usi quei formati — non solo su Qwen4.

Su Vega con RADV 24.2, le scritture in memoria condivisa più piccole di 32 bit
provenienti da invocazioni distinte **possono andare perse**. Le tabelle di
dequantizzazione degli shader sono dichiarate come `int8_t` e `float16_t`, quindi
vengono inizializzate male:

- `patches/vulkan-mxfp4-vega-shared32.patch` — porta `kvalues_mxfp4[16]` da
  `int8_t` a `int` (32 bit). Senza questa patch il backend falliva i confronti
  numerici MXFP4; con la patch ne supera 187.
- `patches/vulkan-iq4nl-vega-shared32.patch` — stessa correzione per
  `kvalues_iq4nl[16]`, in versione intera e in versione float, **più**
  l'inizializzazione della tabella da una sola invocazione. Da applicare *dopo*
  la patch MXFP4. Senza questa, i kernel matrice×matrice IQ4_NL e IQ4_XS
  sbagliavano con errore ≈ 1,0 per n > 8, cioè **su tutto il prefill**: il modello
  leggeva prompt corrotti.

Il commento nella seconda patch registra anche un risultato negativo utile: la
sola inizializzazione da un'unica invocazione, senza il passaggio a 32 bit, **non
correggeva nulla**. È stata lasciata perché innocua.

> Da tenere a mente per il passo 10: queste due patch riguardano le *tabelle di
> dequantizzazione* in memoria condivisa. L'errore IQ4_XS che troveremo in Qwen4 è
> un **terzo** difetto, in un punto diverso (il percorso di prodotto scalare
> intero), e sopravvive a entrambe.

## I vincoli fissati da Lele prima di cominciare

Sono scritti in `evidence/perf/study.json` e hanno guidato ogni decisione:

- **Velocità minima accettabile: 10 token/s in generazione**; valore preferito 20.
- **Contesto nativo**: 1.048.576 token per Qwen4. Non si riduce la finestra per
  far entrare il modello.
- **Ragionamento al livello predefinito/alto, cronologia conservata.**
- **Nessun tetto alla generazione, nessun timeout di inferenza** (`--predict -1`,
  `--timeout -1`): un modello non va giudicato su una risposta troncata.
- **Nessun cambio di precisione silenzioso**: la cache KV di Qwen4 parte in FP16 e
  se si cambia va scritto.
- **Criterio di valutazione**: basta **una** risposta sbagliata per dimostrare che
  quella configurazione può sbagliare quel caso. Una risposta corretta attesta il
  successo di quella singola esecuzione, non dell'insieme. Al primo errore si
  conserva il controesempio e si **fermano le prove identiche**: le verifiche
  successive devono isolare una causa precisa oppure controllare una modifica
  concreta sul caso già fallito.

Quest'ultimo punto è la ragione per cui questa documentazione contiene tanti
risultati negativi: sono il corpo del lavoro, non uno scarto.

[Vincoli, matrice dei profili e valutazione delle fonti](../../evidence/perf/study.json)
