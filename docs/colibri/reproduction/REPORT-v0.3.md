# Colibrì su MI50 · rapporto v0.3 del 21 dicembre 2026

**Qwen3.8-Flash-Next: 16,05 token/s visibili mediani contro 15,09 del controllo Vulkan fresco.** Il cambiamento calcola due righe Q5_1 per wave64 della MI50. Il minimo sale da 13,89 a 14,97 e l’aggregata da 14,98 a 15,73 token/s. Tutti i cinque prompt sono più veloci; magazzino migliora del 2,2% con tutti gli ID generati identici. Sui quattro casi fedeli comuni, l’aggregata sale da 15,21 a 15,91 token/s. Entrambi i verbali introducono dettagli assenti dalla fonte.

Conserviamo il nuovo shader come candidato. Il servizio mantiene la ricetta con riferimento storico 15,40 token/s. È una singola serie appaiata su cinque prompt e l’obiettivo di 17 token/s mediani resta aperto. [Tabella per prompt, fixture, patch e riproduzione](astra/benchmark/vulkan-down-q51-wave32/README.md).
