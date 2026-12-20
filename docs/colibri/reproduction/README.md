# Colibrì — integrazione incrementale v0.1 / Incremental integration v0.1

**Stato: parziale, non release. Checkpoint misure 20 dicembre 2026, 19:28 CET.** Il branch `colibri/repro-v0.1` parte dal commit originale di Astra [947d5ec](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/commit/947d5ec6645340a8cd2e118ebe9a506714d0f3c7).

## Cosa è già integrato / Included now

- [Registro sperimentale](../README.md): sequenza delle modifiche, anche fallite, fino a HIP-06.
- [Backend Vulkan/HIP](../BACKENDS.md): risultati e limiti di confrontabilità, inclusa la sezione HIP-06 scritta da Astra sui log archiviati.
- [Risultati strutturati](../EXPERIMENTS.csv): 152 righe derivate dai rapporti, non log originali.
- [Manifest](manifest.json): revisioni note, configurazione, inventario con hash Git blob dei tre file, hash dei vettori dichiarati da Astra e categorie di artefatti originali mancanti.
- [Verificatore](verify_bundle.py): controllo degli hash, senza accesso GPU e senza avviare benchmark.

**Non ancora integrato:** patch originali applicabili, build/run script effettivamente usati, dipendenze/immagine isolata esatta e hash dei modelli, fixture e dati grezzi. Non inventare comandi o risultati mancanti. Non dichiarare riproduzione riuscita con il solo manifest.

## Come verificare la copia / Check the snapshot

```bash
git clone --branch colibri/repro-v0.1 https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50.git
cd qwen4-amd-instinct-mi50
python3 docs/colibri/reproduction/verify_bundle.py
# Richiedere anche gli artefatti originali:
python3 docs/colibri/reproduction/verify_bundle.py --require-originals
```

Serve Python 3.9+. Il primo comando di verifica controlla integrità dei documenti e degli eventuali artefatti registrati; elenca le categorie mancanti. Il secondo esce con codice 2 quando mancano originali; codice 1 in caso di errori di integrità. Questi non sono test di inferenza.

## Ingresso artefatti Astra / Original artifact intake

Destinazione: `docs/colibri/reproduction/astra/`. Il worker esporta soltanto materiale già chiuso, da una copia in checkout separato, senza alterare la sessione/servizi in corso. Per ogni lotto conservare data UTC, snapshot/commit, patch ordinate, ricetta esatta, dati grezzi e controlli svolti. Non includere pesi, segreti, credenziali, indirizzi o dati privati. Utilizzare l'identità di push già autorizzata; nessun nuovo accesso o cambio dei permessi senza il proprietario. Non fare merge, force-push o pubblicazione upstream.

Formato di `ASTRA-MANIFEST.json` (esempio schematico, non un risultato):

```json
{
  "schema_version": 1,
  "snapshot": "identifier",
  "artifacts": [
    {
      "kind": "source_or_patch_series",
      "path": "patches/series.txt",
      "sha256": "<actual SHA-256>"
    }
  ],
  "pending": ["hip_run", "raw_results"]
}
```

I percorsi sono relativi alla cartella astra e devono riferirsi a file effettivi. Le categorie esatte sono nel manifest principale. Per requisiti con più file, elencarli tutti e documentare l'ordine; un file con un link non è sufficiente per certificare la disponibilità degli originali. Se un sorgente è in un altro commit immutabile, includere riferimento e istruzioni di verifica; il validatore locale non lo scarica. Verificare su un checkout pulito, controllare hash e applicabilità delle patch, poi test numerici e solo dopo misure prestazionali, secondo [BACKENDS.md](../BACKENDS.md). La verifica hash non valida i contenuti, la licenza o la correttezza dei test.

## Workflow versioni

- v0.1: base documentale, HIP-06 e primo lotto incrementale quando disponibile.
- v0.2/v0.3: nuovi branch dal commit precedente, con manifest e nuove prove, non riscrittura dello storico.
- Per ogni revisione, fissare i commit effettivi; aggiornare hash dei file aggiornati nel manifest. Conservare il commit precedente e riportare ciò che cambia.
- Rimandare merge, release e contributo upstream alla verifica e approvazione del proprietario.

## English

The initial branch contains a verified documentation snapshot and an integrity checker, not a fully reproducible runtime. Original artifacts must be exported by Astra or a separate authorized worker from closed snapshots, using the existing authorized GitHub identity and this branch only. No GPU work, service changes, force-pushes, merges, new privileges or upstream publication. Include source/patch provenance, tested build and run recipes for both backends, model and environment checksums, test fixtures and complete raw outcomes. The JSON manifest lists the required categories and the Python tool checks locally supplied file hashes; it cannot establish that the experiment is reproducible or the backend behavior equivalent. Each successive branch starts from a pinned preceding commit and preserves negative and incomplete results.
