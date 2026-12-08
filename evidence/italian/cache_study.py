"""Misura con testo sintetico di lunghezza esatta. La generazione richiede --run."""
import argparse
import hashlib
import json
from pathlib import Path
import time

from measure import ROOT, client, perform, save, settings


DEPTHS = (32768, 65536, 131072)
OPENING = (
    "Registro sintetico del reparto legatoria. I movimenti di una pratica si cumulano.\n"
    "Verbale iniziale. La pratica Ginestra si apre con 46 timbri di ottone.\n"
)
MIDDLE = (
    "Verbale di trasferimento della medesima pratica. Il deposito competente diventa "
    "quello di Isernia. Dal lotto dei timbri ne vengono spediti 19.\n"
)
CLOSING = (
    "Verbale di chiusura. Il deposito ne riacquista 8 e li riceve in giornata. "
    "La chiusura riguarda gli stessi timbri di ottone.\n"
)
WARM = (
    "Per aprire la scheda di consultazione, leggi l'intestazione e restituisci un "
    "oggetto JSON con il nome del reparto nel campo reparto."
)
FOLLOW = (
    "Ora completa la scheda della pratica dei timbri di ottone. Restituisci un "
    "oggetto JSON con i campi pratica (nome), deposito (città), giacenza (numero "
    "finale di timbri) e spiegazione. Nella spiegazione, in italiano standard, "
    "ricostruisci i movimenti e chiarisci a che cosa si riferisce «ne riacquista»."
)
EXPECTED = {"pratica": "Ginestra", "deposito": "Isernia", "giacenza": 35}
OFFICES = ("Vela", "Quarzo", "Menta", "Larice", "Olmo", "Tiglio", "Corallo", "Zaffiro", "Cotone")
SUBJECTS = ("carta filigranata", "fogli di guardia", "tele per copertine",
            "dorsi in tela", "nastri di cotone", "cartoncini da risguardo", "cartelle per mappe")
ENDINGS = ("La distinta porta la firma del personale di turno.", "Il registro indica la provenienza del lotto.",
           "Il controllo visivo conferma i dati della bolla.", "La scheda comprende anche la data di arrivo.",
           "La sezione tecnica conserva una copia della distinta.")


def record(i):
    subject = SUBJECTS[i % len(SUBJECTS)]
    office = OFFICES[(i // len(SUBJECTS)) % len(OFFICES)]
    ending = ENDINGS[(i // (len(SUBJECTS) * len(OFFICES)) + i) % len(ENDINGS)]
    return f"Scheda {i+1}, ufficio {office}. Materiale esaminato: {subject}. {ending}\n"


def corpus(n, pad):
    return (OPENING + "".join(record(i) for i in range(n // 2)) + MIDDLE
            + "".join(record(i) for i in range(n // 2, n))
            + "Controlli contrassegnati nella scheda riepilogativa:" + pad + ".\n" + CLOSING)


def warm_body(options, n, pad):
    return dict(options, cache_prompt=False,
                messages=[{"role": "user", "content": corpus(n, pad) + "\n" + WARM}])


def calibrate(c, options, target, folder):
    trace = []
    def count(n, pad=""):
        body = warm_body(options, n, pad)
        reply = c.post("/v1/chat/completions/input_tokens", json=body)
        trace.append({"schede": n, "padding": pad, "http": reply.status_code, "risposta": reply.text})
        save(folder / "calibrazione.json", trace)
        return reply.raise_for_status().json()["input_tokens"]

    zero = count(0)
    sample = count(64)
    rate = (sample - zero) / 64
    n = max(0, int((target - zero - rate) / rate))
    measured = count(n)
    while measured > target or target - measured > 2 * rate:
        adjustment = (target - measured) / rate
        step = min(-1, int(adjustment)) if adjustment < 0 else max(1, int(adjustment) - 1)
        n += step
        measured = count(n)
    if measured == target:
        return warm_body(options, n, "")
    for symbol in (" A", " x", " sì", " 1"):
        one = count(n, symbol)
        step = (count(n, symbol * 8) - one) / 7
        if step <= 0:
            continue
        guess = max(1, 1 + round((target - one) / step))
        for size in (guess, guess - 1, guess + 1):
            if size > 0 and count(n, symbol * size) == target:
                return warm_body(options, n, symbol * size)
    raise ValueError(f"Conteggio esatto {target} non raggiunto, vedere calibrazione.json")


def grade(text, warm):
    try:
        value = text.strip()
        if value.startswith("```") and value.endswith("```"):
            value = value.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        result = json.loads(value)
        if not isinstance(result, dict):
            raise ValueError("Il JSON non è un oggetto")
    except (ValueError, IndexError) as exc:
        return {"fields_ok": False, "error": str(exc)}
    checks = {}
    for key, expected in ({"reparto": "legatoria"} if warm else EXPECTED).items():
        got = result.get(key)
        if isinstance(expected, str):
            checks[key] = isinstance(got, str) and got.strip().casefold() == expected.casefold()
        else:
            checks[key] = type(got) in (int, float) and got == expected
    if not warm:
        checks["spiegazione_presente"] = isinstance(result.get("spiegazione"), str) and bool(result["spiegazione"].strip())
    return {"fields_ok": all(checks.values()), "checks": checks}


def cache_observations(result):
    use, tm = result["usage"], result["timings"]
    fresh, prev = tm["prompt_n"], tm["cache_n"]
    reported = use["prompt_tokens_details"]["cached_tokens"]
    return {"prompt_total": use["prompt_tokens"], "cache_n": prev, "prompt_n": fresh,
            "counters_agree": prev == reported and fresh + prev == use["prompt_tokens"]}


def run_depth(c, folder, options, target, run):
    folder.mkdir(parents=True, exist_ok=False)
    save(folder / "criteri.json", {
        "target_input_tokens": target, "reparto_all_apertura": "legatoria", "inizio": OPENING,
        "centro": MIDDLE, "fine": CLOSING, "domanda_apertura": WARM, "domanda_successiva": FOLLOW,
        "risultati_attesi": EXPECTED,
        "criterio_manuale": "Italiano standard. La spiegazione deve ricondurre ne ai timbri, "
                            "sottrarre 19 da 46 e aggiungere gli 8 riacquistati.",
        "criterio_cache": "Input iniziale esatto a freddo; nel seguito i contatori devono concordare. "
                          "Registrare il riuso effettivo e se raggiunge la profondità nominale.",
    })
    body = calibrate(c, options, target, folder)
    save(folder / "warm-planned.json", body)
    raw = (folder / "warm-planned.json").read_bytes()
    save(folder / "preparazione.json", {"warm_planned_sha256": hashlib.sha256(raw).hexdigest(),
                                       "input_tokens": target})
    if not run:
        return
    warm = perform(c, folder / "apertura", body)
    warm_check = cache_observations(warm) | grade(warm["content"], warm=True)
    warm_check["cold_exact"] = warm_check["prompt_total"] == target and warm_check["cache_n"] == 0
    save(folder / "apertura" / "verifica.json", warm_check)
    if not all(warm_check[k] for k in ("cold_exact", "counters_agree")):
        raise ValueError(f"Apertura fallita, conservata in {folder}")
    prior = {"role": "assistant", "content": warm["content"]}
    if warm["reasoning"]:
        prior["reasoning_content"] = warm["reasoning"]
    second = dict(options, cache_prompt=True,
                  messages=body["messages"] + [prior, {"role": "user", "content": FOLLOW}])
    follow = perform(c, folder / "seguito", second)
    checked = cache_observations(follow) | grade(follow["content"], warm=False)
    checked["riuso_almeno_target"] = checked["cache_n"] >= target
    checked["riuso_effettivo"] = checked["cache_n"] > 0
    checked["italiano_e_spiegazione"] = "da valutare sul testo integrale"
    save(folder / "seguito" / "verifica.json", checked)
    if not all(checked[k] for k in ("counters_agree", "riuso_effettivo")):
        raise ValueError(f"Controllare il seguito conservato in {folder}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--depth", nargs="+", type=int, choices=DEPTHS, default=DEPTHS)
    parser.add_argument("--temp", nargs="+", type=float, default=[1.0])
    parser.add_argument("--slot", type=int, default=0)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--run", action="store_true", help="esegue inferenza; l'impostazione ordinaria conta soltanto")
    args = parser.parse_args()
    root = args.out or ROOT / f"cache-{time.strftime('%Y%m%d-%H%M%S')}"
    with client() as c:
        for temp in dict.fromkeys(args.temp):
            for target in dict.fromkeys(args.depth):
                folder = root / f"t{temp:g}-n{target}"
                try:
                    run_depth(c, folder, dict(settings(temp), id_slot=args.slot), target, args.run)
                except Exception as exc:
                    if folder.exists() and not isinstance(exc, FileExistsError):
                        save(folder / "errore.json", {"tipo": type(exc).__name__, "messaggio": str(exc)})
                    raise
                print(folder, flush=True)


if __name__ == "__main__":
    main()
