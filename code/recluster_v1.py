"""Re-cluster find_dups_v1 results at different strictness, without re-running the matcher.

  python code\\recluster_v1.py --dir audit\\ghana_dups
      -> prints a sweep of --min-inliers values (clusters, images in multi-image clusters, largest)
  python code\\recluster_v1.py --dir audit\\ghana_dups --min-inliers 40 --write
      -> also writes dups_clusters_min40.csv (file, cluster, size)
"""
import argparse
import csv
import collections
from pathlib import Path


def cluster(files, pairs, thr):
    idx = {f: i for i, f in enumerate(files)}
    par = list(range(len(files)))

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for a, b, n in pairs:
        if n >= thr:
            ra, rb = find(idx[a]), find(idx[b])
            if ra != rb:
                par[ra] = rb
    groups = collections.defaultdict(list)
    for f, i in idx.items():
        groups[find(i)].append(f)
    return list(groups.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--min-inliers", type=int, default=0)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    d = Path(a.dir)
    files = [r["file"] for r in csv.DictReader(open(d / "dups_clusters.csv"))]
    pairs = [(r["a"], r["b"], int(r["inliers"])) for r in csv.DictReader(open(d / "dups_pairs.csv"))]
    print("min_inliers  pairs_kept  clusters  multi  images_in_multi  largest")
    for thr in (15, 20, 25, 30, 40, 60, 100):
        gs = cluster(files, pairs, thr)
        multi = [g for g in gs if len(g) > 1]
        print(f"{thr:>11}  {sum(1 for p in pairs if p[2] >= thr):>10}  {len(gs):>8}  {len(multi):>5}  "
              f"{sum(len(g) for g in multi):>15}  {max(len(g) for g in gs):>7}")
    if a.write and a.min_inliers:
        gs = sorted(cluster(files, pairs, a.min_inliers), key=lambda g: sorted(g)[0])
        out = d / f"dups_clusters_min{a.min_inliers}.csv"
        with open(out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["file", "cluster", "size"])
            for c, g in enumerate(gs, 1):
                for x in sorted(g):
                    w.writerow([x, c, len(g)])
        print("wrote", out)


if __name__ == "__main__":
    main()
