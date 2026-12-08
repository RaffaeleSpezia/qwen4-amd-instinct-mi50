"""Singola misura Vulkan del prefisso già tokenizzato. Nessun campionamento."""
import csv
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from prepara import HERE, INVOCATION, MODEL

BASE = HERE.parents[4]
sys.path.insert(0, str(BASE))
import provider

MARKER = Path("/dev/shm/mi50_occupata")
KFD = Path("/sys/class/kfd/kfd/proc")
REFERENCE_ENV = INVOCATION["environment"]


def measure(lock):
    report = json.loads((HERE / "ricostruzione.json").read_text())
    assert report["residuo_api_con_eog_ipotizzato"] == 0
    assert all((HERE / f"{stem}.ids").stat().st_size for stem in ("alternatives", "prompt", "replay"))
    matches = provider.entry("qwen4-35b-a3b-abliterated")
    assert str(matches["path"]) == MODEL and matches["bytes"] == Path(MODEL).stat().st_size
    for part in matches.get("additional_files", []):
        assert Path(part["path"]).stat().st_size == part["bytes"]
    threads = 12  # server-ub32-122716/server.log
    env = {k: v for k, v in os.environ.items() if not k.startswith(("LLAMA_ARG_", "GGML_", "VK_"))}
    env.update(REFERENCE_ENV)
    env["VK_DRIVER_FILES"] = env["VK_ICD_FILENAMES"]
    assert env["GGML_VK_DISABLE_INTEGER_DOT_PRODUCT"] == env["GGML_VK_MAPPED_KV"] == "1"
    if any(KFD.iterdir()):
        raise RuntimeError("MI50 occupata fuori dal provider")
    if MARKER.exists():
        raise RuntimeError(f"Marker MI50 già presente in {MARKER}")
    provider.cooling_ready()

    dest = HERE / time.strftime("misura-%Y%m%d-%H%M%S")
    dest.mkdir(mode=0o700)
    cmd = [str(HERE / "testa"), "measure", MODEL, str(HERE), str(dest), str(threads)]
    invocation = {"command": cmd, "environment": {**REFERENCE_ENV, "VK_DRIVER_FILES": env["VK_DRIVER_FILES"]},
                  "affinity": sorted(os.sched_getaffinity(0)), "prefisso": report}
    (dest / "invocation.json").write_text(json.dumps(invocation, ensure_ascii=False, indent=2) + "\n")
    proc = None

    def stop(signum, _frame):
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    with MARKER.open("x") as marker:
        marker.write(str(os.getpid()) + "\n")
    try:
        log_path = dest / "log.txt"
        print(f"Misura in {dest}", flush=True)
        with log_path.open("xb") as log:
            proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT,
                                    pass_fds=(lock.fileno(),))
            code = proc.wait()
        if code:
            raise RuntimeError(f"Diagnostica terminata con codice {code}. Vedi {log_path}")
        log = log_path.read_text()
        if "mapped KV in system RAM" not in log:
            raise RuntimeError(f"Allocazione KV mappata non confermata in {log_path}")
        with (dest / "punteggi.tsv").open() as scores:
            records = {int(row["id"]): row for row in csv.DictReader(scores, delimiter="\t")}
        alternatives = {k: records[v["primo_id"]] for k, v in report["alternativi"].items()}
        (dest / "alternative.json").write_text(json.dumps(alternatives, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(alternatives, ensure_ascii=False, indent=2), flush=True)
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
            proc.wait()
        if MARKER.exists() and MARKER.read_text().strip() == str(os.getpid()):
            MARKER.unlink()


if __name__ == "__main__":
    if sys.argv[1:] != ["--misura-vulkan"]:
        raise SystemExit("Uso: python3 run.py --misura-vulkan")
    with (BASE / "state/mi50.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Lock MI50 occupato. Attendere la conclusione del runner.") from None
        measure(lock)
