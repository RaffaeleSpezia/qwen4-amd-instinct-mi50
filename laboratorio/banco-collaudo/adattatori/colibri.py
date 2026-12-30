"""Adattatore Colibrì per la MI50 del Supermicro.

Un braccio = un processo del motore (vedi LEGGIMI: il motore non offre un ripristino in-processo di residenza, calore e code,
e lo shader del down si sceglie alla creazione delle pipeline). Lo stato iniziale identico si ottiene ripartendo dalla stessa
mappa (`scelti.usage`), dallo stesso seme e dalla stessa sequenza di turni; i pesi restano nella RAM dell'helper e nella page cache.
Una sessione già presente e completa viene riletta, non rieseguita."""
import hashlib, json, os, platform, subprocess as sp, sys, time
from pathlib import Path
from .colibri_mi50 import analizza_log

QUI = Path(__file__).resolve().parent / 'colibri_mi50'
def _sha(p):
    with open(p, 'rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()


class Adattatore:
    def __init__(self, conf, modello):
        x = os.path.expandvars                               # i percorsi locali stanno in BANCO_REV03, non nel manifesto
        self.c = conf; self.modello = modello; self.rev = Path(x(conf['rev03'])); self.lavoro = Path(x(conf['lavoro'])); self.helper_mio = False
        self.importa = {k: x(v) for k, v in conf.get('importa', {}).items()}            # {"<caso>/<braccio>/r<n>": "cartella di una sessione già eseguita"}

    def _shader(self, b): return self.rev / 'fixture' / ('shaders-' + b.get('artefatti', {}).get('shader', 'base'))

    def impronta(self, b):
        sh = self._shader(b); return hashlib.sha256(json.dumps(dict(
            binario=self.c['binario_sha256'], shader={p.name: _sha(p) for p in sorted(sh.glob('*.spv'))} if sh.exists() else None,
            script={p.name: _sha(p) for p in sorted(QUI.glob('*.py'))} if not self.c.get('impronta_senza_script') else None,
            immagine=self.c.get('immagine')), sort_keys=True).encode()).hexdigest()

    def prepara(self, campagna):
        self.lavoro.mkdir(parents=True, exist_ok=True)
        def cmd(*a):
            r = sp.run(a, capture_output=True, text=True); return r.stdout.strip() if r.returncode == 0 else None
        amb = dict(ora=time.strftime('%Y-%m-%dT%H:%M:%S%z'), kernel=platform.release(), cpu=cmd('sh', '-c', "lscpu | grep -E 'Model name|Socket|NUMA node' "),
                   clock=Path('/sys/devices/system/clocksource/clocksource0/current_clocksource').read_text().strip(),
                   governor=cmd('sh', '-c', 'cat /sys/devices/system/cpu/cpu1/cpufreq/scaling_governor'), affinita_container='1-5,7-11,13-17,19-23',
                   immagine=self.c.get('immagine'), amdgpu=cmd('sh', '-c', 'cat /sys/module/amdgpu/version 2>/dev/null || modinfo -F vermagic amdgpu'),
                   memoria=cmd('sh', '-c', "grep -E 'MemTotal|MemAvailable|SwapFree' /proc/meminfo"), carico=Path('/proc/loadavg').read_text().strip())
        (self.lavoro / 'ambiente.json').write_text(json.dumps(amb, indent=1, ensure_ascii=False))
        h = self.c.get('helper')
        if h and cmd('docker', 'inspect', '--format', '{{.State.Running}}', h) != 'true':
            sp.run(['docker', 'start', h], check=True, stdout=sp.DEVNULL); self.helper_mio = True

    def chiudi(self):
        if self.helper_mio and not self.c.get('helper_resta_acceso'): sp.run(['docker', 'stop', self.c['helper']], stdout=sp.DEVNULL)

    def ripristina_controllo(self):
        """Dopo un guasto: nessun container del banco vivo, MI50 libera. Lo stato del motore riparte comunque da zero al braccio successivo."""
        for n in sp.run(['docker', 'ps', '--format', '{{.Names}}', '--filter', 'name=fable-rev03-'], capture_output=True, text=True).stdout.split():
            sp.run(['docker', 'stop', n], stdout=sp.DEVNULL)

    def _attendi_gpu(self, limite_s=120):
        """Sincronizzazione prima del cambio: il processo precedente è uscito e il driver ha restituito la VRAM (servono alcuni secondi)."""
        f = Path('/sys/class/drm') / Path('/dev/dri/by-path/pci-0000:05:00.0-render').resolve().name / 'device/mem_info_vram_used'; t0 = time.monotonic()
        while int(f.read_text()) >= 32 * 2**20 or sp.run(['docker', 'ps', '-q', '--filter', 'name=fable-rev03-'], capture_output=True, text=True).stdout.strip():
            if time.monotonic() - t0 > limite_s: raise RuntimeError('la MI50 non si libera')
            time.sleep(2)
        time.sleep(5)

    def esegui(self, b, caso, rip, cartella):
        chiave = f"{caso['id']}/{cartella.parent.name}/r{rip}"; rid = f"{caso['id']}-{cartella.parent.name.replace('#', '-')}-r{rip}"
        ses = Path(self.importa[chiave]) if chiave in self.importa else self.lavoro / rid; t0 = time.monotonic(); importata = chiave in self.importa
        if not (ses / 'run.json').exists():
            if importata: raise RuntimeError(f'sessione da importare assente: {ses}')
            arm = dict(id=b['id'], shader=b.get('artefatti', {}).get('shader', 'base'), env=b.get('flag', {}), binario=b.get('artefatti', {}).get('binario', self.c['binario']),
                       binario_sha256=b.get('artefatti', {}).get('binario_sha256', self.c['binario_sha256']))
            env = dict(os.environ, BANCO_LAVORO=str(self.lavoro), BANCO_REV03=str(self.rev), BANCO_BRACCIO=json.dumps(arm),
                       BANCO_CASO=json.dumps(dict(turni=caso['turni'], imposti=caso.get('imposti', False))))
            self._attendi_gpu()
            with open(self.lavoro / 'banco.log', 'a') as log: rc = sp.run([sys.executable, '-I', str(QUI / 'esegui.py'), rid], env=env, stdout=log, stderr=sp.STDOUT).returncode
            if rc: raise RuntimeError(f'sessione {rid} terminata con codice {rc} (vedi banco.log e {ses})')
        s = analizza_log.leggi(ses); run = s['run']
        if run.get('rc') or run.get('guard') or len(s['turni']) < len(caso['turni']): raise RuntimeError(f"sessione incompleta: rc={run.get('rc')} guardia={run.get('guard')} turni={len(s['turni'])}")
        ip = caso.get('turno_primario', 1); p = s['turni'][ip]; regime = s['turni'][ip + 1:]
        media = lambda k: sum(t[k] for t in regime) / len(regime) if regime else None
        metriche = dict(parete_s=p['parete_s'], replay_s=p['replay_s'], ms_per_posizione=1000 * p['replay_s'] / max(1, p['token'] - 1), prefill_s=p['prefill_s'], decode_s=p['decode_s'],
                        attesa_device_s=p['attesa_device_ms'] / 1000 if p['attesa_device_ms'] is not None else None, cpu_s=p['cpu_s'], primo_evento_s=p['primo_evento_s'],
                        totale_parete_s=sum(t['parete_s'] for t in s['turni'][ip:]), token_totali=sum(t['token'] for t in s['turni'][ip:]),
                        token_al_s=sum(t['token'] for t in s['turni'][ip:]) / sum(t['parete_s'] for t in s['turni'][ip:]), decode_totale_s=sum(t['decode_s'] or 0 for t in s['turni'][ip:]),
                        regime_parete_s=media('parete_s'), regime_replay_s=media('replay_s'), token=p['token'], posizioni_elaborate=p['token'])
        wave = b.get('artefatti', {}).get('shader') == 'wave'
        contatori = dict(passi_quattro_righe=p['forward_decode'], promozioni=p['promozioni'], promozioni_saltate=p['promozioni_saltate'], copie_ram_vram=p['copie_ram_vram'],
                         byte_pcie_stimati=int((p['copie_ram_vram_GiB'] or 0) * 2**30), riusi_chiesti=p['riusi_chiesti'], riusi_copiati=p['riusi_copiati'], riusi_falliti=p['riusi_falliti'],
                         split_chiamate=p['split_chiamate'], staging_chiamate=p['staging_chiamate'], down_wave_passi_stimati=p['staging_chiamate'] if wave else 0,
                         esperti_instradati=p['esperti_instradati'], esperti_su_device=p['esperti_su_device'], hit_ram_cpu=p['hit_ram_cpu'], caricamenti_disco=p['caricamenti_disco'],
                         letture_processo_B=sum(t['letture_processo_B'] or 0 for t in s['turni'][ip:]))
        tempi = dict(caricamento_letture_B=s['avvio'].get('letture_avvio'), caricamento_cpu_s=s['avvio'].get('cpu_avvio'), settori_letti_md0=(run.get('settori_letti') or {}).get('md0'),
                     sessione_inizio=run.get('started'), sessione_fine=run.get('finished'), riscaldamento_s=sum(t['parete_s'] for t in s['turni'][:ip]), importata=importata,
                     cambio_braccio='riavvio del processo', durata_adattatore_s=round(time.monotonic() - t0, 1))
        num = None; cf = cartella.parents[1] / (b.get('controllo') or '') / cartella.name / 'esito.json'
        if b.get('controllo') and cf.exists():
            cs = json.loads(cf.read_text()).get('prove', {}).get('sessione')
            if cs and Path(cs).exists(): num = analizza_log.numerica(p, analizza_log.leggi(cs)['turni'][ip])
        return dict(metriche=metriche, contatori=contatori, tempi=tempi, numerica=num,
                    prove=dict(sessione=str(ses), motore_log_sha256=_sha(ses / 'motore.log'), run_json_sha256=_sha(ses / 'run.json')),
                    turni=[{k: v for k, v in t.items() if k not in ('ids', 'logit')} for t in s['turni']])
