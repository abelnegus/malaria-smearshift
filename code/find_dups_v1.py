"""Shift-tolerant near-duplicate finder (v1).

Why: the 16x16 dHash in audit_malaria_v*.py misses the same field re-shot with a small
shift (Ghana 1455/149 and 1332/585). This script verifies candidates with local feature
matching, which survives shifts, small rotations and exposure changes.

Method
  1. Load every image upright (EXIF applied), grayscale, long side = --size (default 800).
  2. Candidate generation: blurred 24x24 thumbnail, mean-removed, unit norm; cosine
     similarity; each image keeps its --topk most similar neighbours.
  3. Verification: ORB features + ratio test + RANSAC similarity transform.
     A pair is a duplicate when inliers >= --min-inliers (default 15), at least 60% of the
     ratio-test matches are inliers, and the fitted scale is 0.8 to 1.25.
  4. Union-find clusters on duplicate pairs.

Outputs (in --out):  dups_pairs.csv (a, b, inliers, shift_px, scale, angle_deg)
                     dups_clusters.csv (file, cluster, size)   <- same layout as audit clusters
                     dups_summary.json

Usage (PowerShell, from C:\\thesis):
  python code\\find_dups_v1.py --images "C:\\datasets\\Ghana\\Thick\\images" --out audit\\ghana_dups
  Needs:  pip install opencv-python numpy
"""
import argparse
import csv
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps


def load_gray(path, size):
    with Image.open(path) as im:
        try:
            im.draft("L", (size * 2, size * 2))
        except Exception:
            pass
        im = ImageOps.exif_transpose(im).convert("L")
        w, h = im.size
        s = size / max(w, h)
        im = im.resize((max(1, int(w * s)), max(1, int(h * s))), Image.BILINEAR)
        return np.asarray(im)


def thumb_vec(g):
    t = cv2.resize(cv2.GaussianBlur(g, (0, 0), 6), (24, 24), interpolation=cv2.INTER_AREA).astype(np.float32).ravel()
    t -= t.mean()
    n = np.linalg.norm(t)
    return t / n if n > 1e-6 else t


def verify(orb, bf, ga, gb, ka_da, kb_db, min_inliers):
    ka, da = ka_da
    kb, db = kb_db
    if da is None or db is None or len(ka) < 12 or len(kb) < 12:
        return None
    pairs = bf.knnMatch(da, db, k=2)
    good = [m[0] for m in pairs if len(m) == 2 and m[0].distance < 0.75 * m[1].distance]
    if len(good) < min_inliers:
        return None
    pa = np.float32([ka[m.queryIdx].pt for m in good])
    pb = np.float32([kb[m.trainIdx].pt for m in good])
    M, mask = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=4.0)
    if M is None:
        return None
    n = int(mask.sum())
    scale = math.hypot(M[0, 0], M[1, 0])
    if n < min_inliers or n < 0.6 * len(good) or not (0.8 <= scale <= 1.25):
        return None
    ang = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    return n, float(np.hypot(M[0, 2], M[1, 2])), scale, ang


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", type=int, default=800)
    ap.add_argument("--topk", type=int, default=10)
    ap.add_argument("--min-inliers", type=int, default=15)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()

    files = sorted(p for p in Path(a.images).rglob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".tif", ".tiff"))
    if a.limit:
        files = files[: a.limit]
    N = len(files)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    print(f"{N} images; loading ...")

    orb = cv2.ORB_create(nfeatures=1500, fastThreshold=10)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    vecs, feats, grays = [], [], []
    for i, p in enumerate(files):
        g = load_gray(p, a.size)
        vecs.append(thumb_vec(g))
        mk = np.zeros_like(g)  # ignore the outer 12%: fixed lens/window artifacts repeat across a session
        h, w = g.shape
        mk[int(h * 0.12):int(h * 0.88), int(w * 0.12):int(w * 0.88)] = 255
        feats.append(orb.detectAndCompute(g, mk))
        if i % 500 == 0:
            print(f"  {i}/{N}")
    V = np.stack(vecs)
    S = V @ V.T
    np.fill_diagonal(S, -1)

    cand = set()
    k = min(a.topk, N - 1)
    for i in range(N):
        for j in np.argpartition(-S[i], k - 1)[:k]:
            cand.add((min(i, int(j)), max(i, int(j))))
    print(f"{len(cand)} candidate pairs to verify")

    rows = []
    for n, (i, j) in enumerate(sorted(cand)):
        r = verify(orb, bf, None, None, feats[i], feats[j], a.min_inliers)
        if r:
            rows.append((files[i].relative_to(a.images).as_posix(), files[j].relative_to(a.images).as_posix(), *r, i, j))
        if n % 5000 == 0 and n:
            print(f"  verified {n}")

    with open(out / "dups_pairs.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["a", "b", "inliers", "shift_px", "scale", "angle_deg"])
        for r in rows:
            w.writerow([r[0], r[1], r[2], round(r[3], 1), round(r[4], 3), round(r[5], 2)])

    parent = list(range(N))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for r in rows:
        ra, rb = find(r[6]), find(r[7])
        if ra != rb:
            parent[ra] = rb
    roots = {}
    for i in range(N):
        roots.setdefault(find(i), []).append(i)
    cid = {}
    for c, (root, mem) in enumerate(sorted(roots.items(), key=lambda kv: kv[1][0]), 1):
        for m in mem:
            cid[m] = (c, len(mem))
    with open(out / "dups_clusters.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "cluster", "size"])
        for i, p in enumerate(files):
            w.writerow([p.relative_to(a.images).as_posix(), *cid[i]])
    sizes = [len(m) for m in roots.values()]
    multi = [s for s in sizes if s > 1]
    summary = dict(n_images=N, candidates=len(cand), duplicate_pairs=len(rows), n_clusters=len(roots),
                   n_multi_image_clusters=len(multi), images_in_multi_image_clusters=sum(multi),
                   largest_cluster=max(sizes))
    json.dump(summary, open(out / "dups_summary.json", "w"), indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
