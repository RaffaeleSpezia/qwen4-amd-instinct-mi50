#!/usr/bin/env python3
"""Verify the documented snapshot and locally imported artifact hashes.
This does not run Colibri or certify numerical/benchmark correctness.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = Path(__file__).resolve().with_name("manifest.json")


def safe_path(root, relative):
    p = Path(relative)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError(f"unsafe artifact path: {relative}")
    candidate = (root / p).resolve()
    if not candidate.is_relative_to(root.resolve()) or not candidate.is_file():
        raise ValueError(f"missing or out-of-scope file: {relative}")
    return candidate


def file_sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_blob_sha(path):
    digest = hashlib.sha1()
    digest.update(f"blob {path.stat().st_size}\0".encode())
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-originals", action="store_true",
                        help="fail if any required original artifact category is absent")
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    errors = []
    for item in manifest["evidence"]:
        try:
            path = safe_path(ROOT, item["path"])
            if git_blob_sha(path) != item["git_blob_sha"]:
                raise ValueError(f"snapshot Git blob hash mismatch: {item['path']}")
            print(f"OK snapshot: {item['path']}")
        except (ValueError, OSError) as exc:
            errors.append(str(exc))
    required = set(manifest["required_original_kinds"])
    verified = set()
    original_manifest = ROOT / manifest["original_manifest"]
    if original_manifest.is_file():
        try:
            original_manifest = safe_path(ROOT, manifest["original_manifest"])
            original = json.loads(original_manifest.read_text(encoding="utf-8"))
            for item in original["artifacts"]:
                try:
                    path = safe_path(original_manifest.parent, item["path"])
                    if file_sha256(path) != item["sha256"].lower():
                        raise ValueError(f"SHA256 mismatch: {item['path']}")
                    verified.add(item["kind"])
                    print(f"OK artifact: {item['kind']} {item['path']}")
                except (KeyError, ValueError, OSError, TypeError) as exc:
                    errors.append(str(exc))
        except (KeyError, ValueError, OSError, TypeError) as exc:
            errors.append(f"invalid original manifest: {exc}")
    missing = sorted(required - verified)
    for kind in missing:
        print(f"PENDING original: {kind}")
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    if missing and args.require_originals:
        return 2
    print("Snapshot integrity checked; this is not a reproduction test.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
