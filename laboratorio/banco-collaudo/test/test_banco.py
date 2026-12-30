#!/usr/bin/env python3
"""Test del coordinatore con l'adattatore finto. Uso: python3 test/test_banco.py"""
import json, shutil, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import banco
from adattatori.finto import Adattatore


def campagna(tmp, bracci, conf=None, rip=2):
    m = dict(nome='prova', risultati=str(tmp / 'ris'), adattatore=dict(nome='finto', **(conf or {})), modello=dict(nome='finto', sha='x'),
             casi=dict(casi=[dict(id='caso', lavoro=100)]),
             bracci=dict(controllo='B', ordine=[b['id'] for b in bracci], bracci=bracci),
             criteri=dict(metrica_primaria='parete_s', ripetizioni=rip, soglia_minima_pct=1.0, controllo_di_chiusura=True))
    p = tmp / 'campagna.json'; p.write_text(json.dumps(m)); ad = Adattatore(m['adattatore'], m['modello'])
    return banco.Campagna(p, ad), ad

B = dict(id='B', flag={})
COP = [dict(contatore='kernel_variante', min=1)]


class Prove(unittest.TestCase):
    def setUp(self): self.tmp = Path(tempfile.mkdtemp())
    def tearDown(self): shutil.rmtree(self.tmp)
    def dec(self, rap): return {r['braccio']: r['decisione'] for r in rap['righe']}

    def test_selezione(self):
        c, _ = campagna(self.tmp, [B, dict(id='C', controllo='B', flag=dict(guadagno=0.10), copertura=COP),
                                   dict(id='E', controllo='B', flag=dict(guadagno=-0.05), copertura=COP),
                                   dict(id='N', controllo='B', flag=dict(guadagno=0.001), copertura=COP),
                                   dict(id='S', controllo='B', flag=dict(guadagno=0.10, sbaglia=1), copertura=COP)])
        d = self.dec(c.esegui())
        self.assertEqual((d['B'], d['C'], d['E'], d['N'], d['S']), ('controllo', 'promettente', 'negativo', 'inconcludente', 'scartato: differenze numeriche'))

    def test_percorso_inattivo_non_bocciato(self):
        c, _ = campagna(self.tmp, [B, dict(id='D', controllo='B', flag=dict(guadagno=-0.2, inerte=1), copertura=COP)])
        self.assertEqual(self.dec(c.esegui())['D'], 'percorso non esercitato: non giudicabile')

    def test_reset_B_variante_B(self):
        var = dict(id='X', controllo='B', flag=dict(guadagno=0.1, sporca=1), copertura=COP)
        c, _ = campagna(self.tmp, [B, var]); r = [x for x in c.esegui(chiusura=True, motivo='dubbio', nota='verifica reset')['righe'] if x['braccio'] == 'B'][0]
        self.assertLess(abs(r['deriva_controllo_pct']), 0.5)            # col ripristino il controllo di chiusura coincide
        shutil.rmtree(self.tmp / 'ris')
        c, _ = campagna(self.tmp, [B, var], conf=dict(senza_ripristino=1)); r = [x for x in c.esegui(chiusura=True, motivo='dubbio', nota='verifica reset')['righe'] if x['braccio'] == 'B'][0]
        self.assertGreater(r['deriva_controllo_pct'], 2)                # senza ripristino il residuo si vede (alla seconda ripetizione anche il controllo parte sporco)

    def test_riuso_e_ripresa(self):
        bracci = [B, dict(id='C', controllo='B', flag=dict(guadagno=0.1), copertura=COP)]
        c, ad = campagna(self.tmp, bracci); (self.tmp / 'ris').mkdir(); (self.tmp / 'ris' / 'FERMA').touch()
        c.esegui(); self.assertEqual(len(ad.chiamate), 0)               # fermato al confine
        (self.tmp / 'ris' / 'FERMA').unlink(); c.esegui(); n = len(ad.chiamate); self.assertEqual(n, 2)
        f = c.cartella('C', 'caso', 1) / 'esito.json'; e = json.loads(f.read_text()); e['stato'] = 'interrotto'; f.write_text(json.dumps(e))
        c2, ad2 = campagna(self.tmp, bracci); c2.esegui(); self.assertEqual(ad2.chiamate, [('C', 'caso', 1)])   # riprende solo ciò che manca

    def test_invalidazione(self):
        bracci = [B, dict(id='C', controllo='B', flag=dict(guadagno=0.1), copertura=COP)]
        c, _ = campagna(self.tmp, bracci, rip=1); c.esegui()
        bracci[1] = dict(bracci[1], flag=dict(guadagno=0.2))            # la variante cambia: solo i suoi esiti decadono
        c2, ad2 = campagna(self.tmp, bracci, rip=1); c2.esegui()
        self.assertEqual([x[0] for x in ad2.chiamate], ['C']); self.assertTrue(any((self.tmp / 'ris' / '_invalidati').iterdir()))

    def test_errore_ripristina_controllo(self):
        c, ad = campagna(self.tmp, [B, dict(id='K', controllo='B', flag=dict(esplode=1))], rip=1)
        self.assertEqual(self.dec(c.esegui(chiusura=True, motivo='anomalia', nota='guasto simulato'))['K'], 'errore di esecuzione'); self.assertEqual(ad.ripristini, 1)
        self.assertEqual(ad.chiamate[-1][0], 'B')                       # dopo il guasto il controllo di chiusura gira comunque

    def test_repliche_mirate(self):
        c, ad = campagna(self.tmp, [B, dict(id='X', flag=dict(guadagno=0.1)), dict(id='Y')], rip=3)
        c.esegui()
        self.assertEqual(len(ad.chiamate), 3)
        for args in [(['X'], 2), (None, 2, 'dubbio', 'dati discordanti'), (['X'], 3, 'rumore', 'salto')]:
            with self.assertRaises(ValueError): c.esegui(*args)
        c.esegui(['B','X'], 2, 'promettente', 'risparmio 10%')
        self.assertEqual(len(ad.chiamate), 5)
        with self.assertRaises(ValueError): c.esegui(['X'], 3, 'dubbio', 'riprova')
        c.esegui(['B','X'], 3, 'rumore', 'dispersione superiore al delta')
        self.assertEqual(len(ad.chiamate), 7)
        self.assertIn('dispersione', (c.dir / 'diario.log').read_text())

    def test_riuso_senza_preparazione(self):
        c, ad = campagna(self.tmp, [B])
        c.esegui()
        ad.prepara = lambda _: self.fail('preparazione inutile')
        c.esegui()
        with self.assertRaises(ValueError): c.esegui(chiusura=True)

if __name__ == '__main__': unittest.main(verbosity=1)
