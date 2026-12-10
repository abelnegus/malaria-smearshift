"""Write a file manifest (relative path, size, SHA-256) for a dataset folder.

The manifest lets anyone who downloads the same dataset check that they have
the same files we audited. Commit the manifest, never the data.

  python code\\make_manifest_v1.py --root "C:\\datasets\\Ghana\\Thick" --out data\\manifests\\ghana_thick.csv
"""
import argparse
import csv
import hashlib
import os
from pathlib import Path


def sha256(path, block=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(block)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    root = Path(a.root)
    if not root.is_dir():
        raise SystemExit(f"folder not found: {root}")
    rows = []
    for dp, _, fn in os.walk(root):
        for f in sorted(fn):
            p = Path(dp) / f
            rows.append((p.relative_to(root).as_posix(), p.stat().st_size, sha256(p)))
    rows.sort()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["path", "size_bytes", "sha256"])
        w.writerows(rows)
    print(f"{len(rows)} files -> {a.out}")


if __name__ == "__main__":
    main()
