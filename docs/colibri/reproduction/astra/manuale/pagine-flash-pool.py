"""Keep all GGUF pages needed outside the warm Vulkan expert tiers in RAM."""
import ctypes
import json
import os
import signal
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0,str(root/"colibri/c/tools"))
from gguf_reader import GGUFReader

page = os.sysconf("SC_PAGE_SIZE")
def blocked_ranges(path, is_main_shard):
    size = path.stat().st_size
    with GGUFReader(path) as gg:
        # Metadata, tokenizer, alignment pages and all non-expert tensors stay available.
        first = min((t["abs_offset"] for t in gg.tensors),default=size)
        ranges = [(0,first)]
        for t in gg.tensors:
            if is_main_shard and t["name"].endswith("_exps.weight"):
                continue
            ranges.append((t["abs_offset"],t["abs_offset"]+t["nbytes"]))
    merged = []
    for lo,hi in sorted(ranges):
        lo = lo//page*page
        hi = min(size, (hi+page-1)//page*page)
        if hi<=lo: continue
        if merged and lo<=merged[-1][1]: merged[-1]=(merged[-1][0],max(hi,merged[-1][1]))
        else: merged.append((lo,hi))
    return size,merged

def inventory(directory=None):
    if directory is None:
        directory = root / "modelli/flash-next"
    manifest = json.loads((root/"stato/flash-verificato.json").read_text())
    for item in manifest["files"]:
        path=directory/item["path"]
        size,ranges=blocked_ranges(path,item["path"].startswith("UD-Q4_K_XL/"))
        if size!=item["size"]: raise ValueError(f"GGUF cambiato: {path.name}")
        yield path,size,ranges

if __name__=="__main__":
    def stop(signum, frame):
        raise SystemExit(0)
    signal.signal(signal.SIGTERM, stop)
    lib=ctypes.CDLL(None,use_errno=True)
    lib.mmap.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_long]
    lib.mmap.restype=ctypes.c_void_p
    lib.mlock.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
    total=0
    for path,size,ranges in inventory():
        with path.open("rb") as f:
            start=lib.mmap(None,size,1,1,f.fileno(),0)
        if start==ctypes.c_void_p(-1).value: raise OSError(ctypes.get_errno(),path.name)
        for lo,hi in ranges:
            if lib.mlock(start+lo,hi-lo): raise OSError(ctypes.get_errno(),path.name)
        held=sum(hi-lo for lo,hi in ranges)
        total+=held
        print("RESIDENT",held,path.name,flush=True)
    print("READY",total,flush=True)
    while True: signal.pause()
