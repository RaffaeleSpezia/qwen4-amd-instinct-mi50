# Hardware Colibrì su MI50 / Colibrì MI50 hardware inventory

**2026-12-21.** Inventario acquisito dopo il rilascio della MI50. Letture del sistema senza privilegi elevati e analisi di misure precedenti. / Recorded on 21 December after the MI50 handoff, using unprivileged system reads and archived measurements.

## Sistema / System

| Componente / Component | Riscontro / Observed value |
|---|---|
| Scheda madre / Baseboard | Supermicro `X9DRi-LN4+/X9DR3-LN4+`, REV:1.20A. Il firmware espone un nome comune alle due varianti. / Firmware exposes a shared name for both variants. |
| BIOS | American Megatrends Inc., 3.2, 2015-03-04 (SMBIOS 03/04/2015, MM/DD/YYYY). |
| CPU | 2 × Intel Xeon E5-2620 v2, Ivy Bridge. 6 core fisici × 2 thread per socket, 12 core e 24 thread totali. / 6 physical cores × 2 threads per socket, 12 physical cores and 24 threads total. |
| Frequenze / Frequencies | Base 2.10 GHz; CPUFreq min–max 1.20–2.60 GHz. Intervallo dichiarato dal sistema. / Reported frequency range. |
| ISA | x86-64, SSE/SSE2/SSE3/SSSE3/SSE4.1/SSE4.2, AVX, F16C, AES-NI. I flag CPU escludono AVX2 e FMA. / AVX2 and FMA are absent from the exposed CPU flags. |
| RAM | 176 GiB installati / installed (20 × 8 GiB + 1 × 16 GiB). Linux MemTotal 168.85 GiB (177,052,044 KiB). |
| GPU | AMD Radeon Instinct MI50, gfx906. Classe / nominal 32 GiB HBM2. VRAM disponibile al driver / driver-reported total 34,342,961,152 B (31.984375 GiB). |
| NUMA GPU | Nodo 0, socket 0, CPU logiche 0–5 e 12–17. / Node 0, socket 0, logical CPUs 0–5 and 12–17. |

| Socket / nodo | CPU logiche / logical CPUs | Canali / channels (GiB) | DIMM | Installati / installed | Linux MemTotal |
|---|---|---|---:|---:|---:|
| P1 / 0 | 0–5, 12–17 | A 24 · B 24 · C 24 · D 24 | 12 | 96 GiB | 94.11 GiB |
| P2 / 1 | 6–11, 18–23 | E 24 · F 24 · G 32 · H 0 | 9 | 80 GiB | 74.74 GiB |

**IT.** Le distanze NUMA riportate dal kernel sono 10 sullo stesso nodo e 21 tra i nodi, in entrambe le direzioni. Sono distanze relative. Le latenze misurate in nanosecondi sono nella tabella delle prove.

**EN.** The kernel reports relative NUMA distances of 10 within a node and 21 across nodes in either direction. Measured memory latency in nanoseconds appears in the benchmark table.

## DIMM installati / Installed DIMMs

**IT.** Ogni riga corrisponde a un modulo DDR3 RDIMM registrato ECC, **2Rx4**, 72 bit totali e 64 dati. SMBIOS indica ECC multibit e EDAC conferma dimensione, canale, slot, dispositivi x4 e modalità S4ECD4ED di ogni modulo. I due campi SMBIOS *Speed* e *Configured Speed* valgono entrambi 1066 MT/s per tutti i moduli. La colonna «Targa» riporta il grado nominale ricavato dal part number con le tabelle dei produttori. Gli unici posti vuoti sono P2-DIMMH1, H2 e H3.

**EN.** Every occupied slot contains a registered ECC DDR3 DIMM, **2 ranks, x4 devices**, 72 total bits and 64 data bits. SMBIOS reports multi-bit ECC. Linux EDAC independently confirms each slot, channel, capacity, x4 organization and S4ECD4ED mode. SMBIOS reports both *Speed* and *Configured Speed* as 1066 MT/s throughout. “Rated” is the vendor speed grade decoded from the reported part number. P2-DIMMH1, H2 and H3 are empty. [Samsung DDR3 module speed codes](https://download.semiconductor.samsung.com/resources/product-guide/DDR3_Product_guide_Oct.16%5B2%5D-0.pdf) · [Micron MT36JSF1G72PZ speed grades, table 1](https://www.mouser.com/datasheet/2/671/jsf36c1gx72pz-1283758.pdf)

| Locator | NUMA | Canale / channel | Produttore / maker | Part number SMBIOS | GiB | Targa / rated (MT/s) | Config. (MT/s) |
|---|---:|---:|---|---|---:|---:|---:|
| P1-DIMMA1 | 0 | 0 | Samsung | `M393B1K70CH0-YH9` | 8 | 1333 | 1066 |
| P1-DIMMA2 | 0 | 0 | Micron | `36JSF1G72PZ-1G4M1` | 8 | 1333 | 1066 |
| P1-DIMMA3 | 0 | 0 | Micron | `36JSF1G72PZ-1G4M1` | 8 | 1333 | 1066 |
| P1-DIMMB1 | 0 | 1 | Samsung | `M393B1K70CH0-YH9` | 8 | 1333 | 1066 |
| P1-DIMMB2 | 0 | 1 | Samsung | `M393B1K70DH0-YH9` | 8 | 1333 | 1066 |
| P1-DIMMB3 | 0 | 1 | Micron | `36JSF1G72PZ-1G4M1` | 8 | 1333 | 1066 |
| P1-DIMMC1 | 0 | 2 | Samsung | `M393B1K70CH0-CH9` | 8 | 1333 | 1066 |
| P1-DIMMC2 | 0 | 2 | Micron | `36JSF1G72PZ-1G4M1` | 8 | 1333 | 1066 |
| P1-DIMMC3 | 0 | 2 | Micron | `36JSF1G72PZ-1G4M1` | 8 | 1333 | 1066 |
| P1-DIMMD1 | 0 | 3 | Samsung | `M393B1K70CH0-CH9` | 8 | 1333 | 1066 |
| P1-DIMMD2 | 0 | 3 | Samsung | `M393B1K70CH0-YH9` | 8 | 1333 | 1066 |
| P1-DIMMD3 | 0 | 3 | Samsung | `M393B1K70CH0-CH9` | 8 | 1333 | 1066 |
| P2-DIMME1 | 1 | 0 | Micron | `36JSF1G72PZ-1G4M1` | 8 | 1333 | 1066 |
| P2-DIMME2 | 1 | 0 | Samsung | `M393B1K70CH0-YH9` | 8 | 1333 | 1066 |
| P2-DIMME3 | 1 | 0 | Micron | `36JSF1G72PZ-1G4M1` | 8 | 1333 | 1066 |
| P2-DIMMF1 | 1 | 1 | Micron | `36JSF1G72PZ-1G4M1` | 8 | 1333 | 1066 |
| P2-DIMMF2 | 1 | 1 | Samsung | `M393B1K70CH0-YH9` | 8 | 1333 | 1066 |
| P2-DIMMF3 | 1 | 1 | Micron | `36JSF1G72PZ-1G4M1` | 8 | 1333 | 1066 |
| P2-DIMMG1 | 1 | 2 | Samsung | `M393B2G70DB0-YK0` | 16 | 1600 | 1066 |
| P2-DIMMG2 | 1 | 2 | Micron | `36JSF1G72PZ-1G4M1` | 8 | 1333 | 1066 |
| P2-DIMMG3 | 1 | 2 | Samsung | `M393B1K70CH0-CH9` | 8 | 1333 | 1066 |

## Percorso PCIe / PCIe path

| Segmento osservato / Observed segment | Collegamento negoziato / Negotiated link |
|---|---|
| MI50 e porta downstream del bridge AMD / MI50 and AMD downstream bridge port | 16.0 GT/s ×16, PCIe 4.0 |
| Porta upstream del bridge AMD e root port Intel / AMD upstream bridge port and Intel root port | 8.0 GT/s ×16, PCIe 3.0 |

**IT.** Tra RAM e MI50 il segmento più lento è Gen3 ×16. Applicando la codifica 128b/130b si ottengono al massimo **15,75 GB/s (14,67 GiB/s) per direzione**, prima dell’overhead di pacchetti e transazioni. Si tratta di un limite calcolato. Le copie misurate sono riportate sotto.

**EN.** Host traffic traverses the Gen3 ×16 upstream link. With 128b/130b line encoding, its theoretical one-way ceiling is **15.75 GB/s (14.67 GiB/s)** before packet and transaction overhead. Measured transfers follow.

## Misure archiviate / Archived measurements

Mediane. Il separatore decimale in tabella è il punto. / Medians. Columns 0 and 1 designate the memory node or the requested policy as specified.

| Operazione / Operation | Nodo 0 / local | Nodo 1 / remote | Metodo / Method |
|---|---:|---:|---|
| CPU memcpy, 64 MiB | 1867.37 MiB/s | 1255.83 MiB/s | 1 core, 5 campioni / samples |
| CPU pointer chase, 64 MiB | 153.95 ns | 256.65 ns | 1 core, 5 campioni / samples |
| Vulkan H2D, driver buffer, 64 MiB | 12.16 GiB/s | 12.17 GiB/s | 12 copie / copies, wall incl. submit + fence |
| Vulkan H2D, driver buffer, 4 KiB | 99.15 µs | 98.86 µs | wall; timestamp GPU / GPU time 6.88 / 6.72 µs |
| Vulkan H2D, pagine anonime importate / imported anonymous pages, 64 MiB | 6.57 GiB/s | 8.82 GiB/s | 12 copie / copies, wall, 16,384 pagine / pages verified |
| HIP RAM registrata → HBM / registered RAM → HBM, 64 MiB | 4.903 ms · 12.75 GiB/s | 6.880 ms · 9.08 GiB/s | 5 copie / copies, HIP events, 16,384 pagine / pages verified per node |

**IT.** Il core CPU era sempre sul nodo 0. Per i buffer Vulkan standard è noto il vincolo di allocazione richiesto, mentre la residenza fisica delle pagine resta ignota. Nella serie con pagine anonime la residenza è verificata; l’ordine fisso locale poi remoto limita l’interpretazione della differenza. Per HIP a due socket la sorgente fisica è la RAM registrata; l’API chiama la copia *DeviceToDevice* perché usa un alias device di quella RAM. Le sonde misurano comandi di copia espliciti. L’identità del motore DMA fisico non è stata tracciata.

**EN.** The CPU core stayed on node 0. The regular Vulkan driver-buffer tests identify the requested memory policy; physical placement could not be established. The imported-page tests verify placement but always ran local first. In the two-socket HIP test, the source was registered system RAM addressed through a device alias, hence the *DeviceToDevice* API argument. These probes time explicit buffer copies. The physical DMA engine was not traced.

**IT.** Altre due sonde HIP, senza attribuzione NUMA, danno 11,97 GiB/s su 8 MiB e 15,84 / 14,72 µs su 4 KiB (HIP-002 / HIP-003, eventi GPU, 7 campioni ciascuna). Il ritorno **VRAM → RAM** ha superato la verifica dei dati. I log di queste sonde conservano tempi solo per l’andata. Restano ignote banda e latenza di ritorno e la banda isolata delle letture shader di pesi in RAM durante il decode.

**EN.** Two HIP probes without a verified NUMA placement measured 11.97 GiB/s at 8 MiB and 15.84 / 14.72 µs at 4 KiB (HIP-002 / HIP-003, GPU events, seven samples each). **VRAM → RAM** readback passed the data check. These logs record timings for the forward copy only. Sustained readback bandwidth, readback latency and isolated shader bandwidth for host-resident expert weights during decode remain unknown.

## Fonti e verifiche / Sources and checks

- **Firmware e RAM / Firmware and RAM.** Linux DMI board/BIOS attributes, SMBIOS Type 16/17 as exported by udev, Linux EDAC per-controller and per-DIMM sysfs. Compared all 21 populated slots by socket, channel, slot and capacity.
- **CPU e nodi / CPU and nodes.** `lscpu`, CPUFreq, `numactl --hardware`, Linux global and per-node MemTotal.
- **GPU e PCIe / GPU and PCIe.** AMDGPU product name and total VRAM, PCI sysfs current speed and width at each endpoint and bridge, GPU NUMA node and local CPU list. The archived HIP probes identify gfx906.
- **Misure CPU/Vulkan / CPU and Vulkan measurements.** Archived Colibrì NUMA experiment, logs `ram-{0,1}.log`, `bus-{0,1}.log`, `bus-anonime-{0,1}.log` and probe sources `ram.c`, `bus.c`. Medians recomputed from the logged samples.
- **Misure HIP / HIP measurements.** `HIP-002` and `HIP-003` memory logs and `sonda.hip`; `HIP-PAGINE-DUE-SOCKET-R1` probe log and `pagine-hip.cpp`. [Registro Colibrì / Colibrì experiment register](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/fa213913b7fb3e98e8833b584a768edd0a2d8724/docs/colibri/README.md) · [Backend e metodologia / Backends and methodology](https://github.com/RaffaeleSpezia/qwen4-amd-instinct-mi50/blob/fa213913b7fb3e98e8833b584a768edd0a2d8724/docs/colibri/BACKENDS.md).
