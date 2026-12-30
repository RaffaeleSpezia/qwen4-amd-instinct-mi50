"""Adattatore finto, deterministico, per i test del coordinatore: nessun modello, nessuna GPU.
Tiene uno «stato del motore» (mappa esperti, contatori) per verificare che il ripristino fra bracci funzioni."""
import hashlib, json


class Adattatore:
    def __init__(self, conf, modello):
        self.conf = conf; self.stato = None; self.chiamate = []; self.ripristini = 0; self.preparazioni = 0

    def impronta(self, braccio):                       # cambia se cambia un artefatto del braccio
        return hashlib.sha256(json.dumps([self.conf.get('versione', 1), braccio.get('artefatti')], sort_keys=True).encode()).hexdigest()

    def prepara(self, campagna): self.preparazioni += 1; self.stato = dict(mappa='iniziale', sporco=0)
    def chiudi(self): self.stato = None
    def ripristina_controllo(self): self.ripristini += 1; self.stato = dict(mappa='iniziale', sporco=0)

    def esegui(self, braccio, caso, rip, cartella):
        f = braccio.get('flag', {}); self.chiamate.append((braccio['id'], caso['id'], rip))
        if f.get('esplode'): raise RuntimeError('guasto simulato')
        self.ripristina_stato()                        # ogni braccio parte dalla stessa mappa
        tempo = caso['lavoro'] * (1 - f.get('guadagno', 0)) + self.stato['sporco']
        if f.get('sporca'): self.stato['sporco'] = 5   # una variante che lascerebbe residui, se il ripristino mancasse
        cont = dict(passi=caso['lavoro'], kernel_variante=0 if f.get('inerte') else (caso['lavoro'] if f.get('guadagno') else 0))
        return dict(metriche=dict(parete_s=tempo + 0.01 * (rip % 2)), contatori=cont, tempi=dict(cambio_s=0.0, ripristino_s=0.0),
                    numerica=dict(nan=0, argmax_diversi=1 if f.get('sbaglia') else 0, delta_max=0.0), digest_stato_iniziale='iniziale')

    def ripristina_stato(self):
        if not self.conf.get('senza_ripristino'): self.stato = dict(mappa='iniziale', sporco=0)
