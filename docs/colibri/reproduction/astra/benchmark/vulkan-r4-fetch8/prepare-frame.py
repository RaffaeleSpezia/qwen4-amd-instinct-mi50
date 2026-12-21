"""Use the GGUF reader from the restored mixed-stage worktree. No weights are distributed."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

from gguf_reader import GGUFReader

here = Path(__file__).resolve().parent
frame = json.loads((here / "frame.json").read_bytes())
shard, output = map(Path, sys.argv[1:])
out = output / "q4-q51"
out.mkdir(parents=True, exist_ok=True)
shutil.copyfile(here / "rotte.txt", output / "rotte.txt")
with GGUFReader(shard) as gg:
    for part, hashes in frame["pesi"].items():
        name = f"blk.{frame['layer']}.ffn_{part}_exps.weight"
        t, = (value for value in gg.tensors if value["name"] == name)
        assert t["dims"][2] == 512 and t["ggml_type"] == (7 if part == "down" else 12)
        assert t["nbytes"] % 512 == 0
        size = t["nbytes"] // 512
        with (out / part).open("wb") as file:
            for expert in dict.fromkeys(frame["ids"]):
                gg.f.seek(t["abs_offset"] + expert * size)
                buf = gg.f.read(size)
                assert len(buf) == size
                file.write(buf)
        with (out / part).open("rb") as file:
            assert hashlib.file_digest(file, "sha256").hexdigest() == hashes["blob_sha256"]
