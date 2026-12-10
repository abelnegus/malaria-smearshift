#!/usr/bin/env python3
"""Audit script for malaria microscopy datasets (NIH thick, Lacuna, Sudan, ...).

It does NOT modify your data. It reads every image header and every annotation
file it can understand, and writes a report you can send back for review.

Install:  pip install pillow

Run once per dataset root (for NIH run it once per archive):
  python audit_malaria.py audit --name nih_pf  --root /data/NIH_Falciparum_thick --out audit_out
  python audit_malaria.py audit --name nih_unf --root /data/NIH_Uninfected_thick --out audit_out
  python audit_malaria.py audit --name lacuna  --root /data/lacuna              --out audit_out

Then compare datasets (cross-dataset near-duplicates and a side-by-side table):
  python audit_malaria.py compare --out audit_out nih_pf nih_unf lacuna

Outputs in --out:  <name>_images.csv, <name>_report.md, <name>_summary.json, compare.md
Options: --no-hash (skip duplicate check, faster), --limit N (first N images, quick test),
         --group-depth K (use path component K below root as patient/slide id;
         default = the image's parent folder name).
"""
import argparse
import collections
import csv
import json
import os
import re
import statistics
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageOps

Image.MAX_IMAGE_PIXELS = None
IMG_EXT = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp"}
ANN_EXT = {".txt", ".xml", ".json", ".csv"}
NUM = re.compile(r"^-?\d+(\.\d+)?$")


def toks(line):
    return [t for t in re.split(r"[,\s;]+", line.strip()) if t]


def popcount(x):
    return bin(x).count("1")


# ----------------------------------------------------------------- images
def image_info(path, do_hash):
    info = {}
    with Image.open(path) as im:
        info["raw_w"], info["raw_h"] = im.size
        info["mode"] = im.mode
        exif = im.getexif()
        orient = exif.get(274, 1)
        info["orientation"] = orient
        info["make"] = " ".join(str(exif.get(271, "")).replace("\x00", " ").split())
        info["model"] = " ".join(str(exif.get(272, "")).replace("\x00", " ").split())
        dt = ""
        try:
            dt = exif.get_ifd(0x8769).get(36867, "")
        except Exception:
            pass
        info["datetime"] = str(dt or exif.get(306, ""))
        if orient in (5, 6, 7, 8):
            info["tw"], info["th"] = info["raw_h"], info["raw_w"]
        else:
            info["tw"], info["th"] = info["raw_w"], info["raw_h"]
        info["hash"] = ""
        if do_hash:
            try:
                try:
                    im.draft("RGB", (160, 160))  # fast reduced decode for JPEG
                except Exception:
                    pass
                if HASH_EXIF:  # hash the upright picture so rotated copies of one field match
                    im = ImageOps.exif_transpose(im)
                g = im.convert("L")
                w, h = g.size
                g = g.crop((int(w * 0.25), int(h * 0.25), int(w * 0.75), int(h * 0.75))).resize((17, 16))
                px = g.tobytes()
                bits = 0
                for r in range(16):
                    for c in range(16):
                        bits = (bits << 1) | (1 if px[r * 17 + c] > px[r * 17 + c + 1] else 0)
                info["hash"] = f"{bits:064x}"
            except Exception:
                info["hash"] = ""
    return info


# ------------------------------------------------------------ annotations
def try_nih(lines):
    """NLM thick-smear txt: line 1 = 'N height width', then one object per line."""
    rows = [l for l in lines if l.strip()]
    if not rows:
        return None
    t = toks(rows[0])
    if len(t) != 3 or not all(NUM.match(x) for x in t):
        return None
    n, h, w = int(float(t[0])), int(float(t[1])), int(float(t[2]))
    objs, bad = [], 0
    for ln in rows[1:]:
        tk = toks(ln)
        if len(tk) < 7:
            bad += 1
            continue
        cls = "wbc" if "white" in tk[1].lower() else "parasite"
        shape = tk[3]
        try:
            cx, cy = float(tk[5]), float(tk[6])
            r = None
            if shape.lower().startswith("circle") and len(tk) >= 9:
                px, py = float(tk[7]), float(tk[8])
                r = ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5
        except ValueError:
            bad += 1
            continue
        objs.append(dict(cls=cls, cx=cx, cy=cy, r=r, shape=shape))
    return dict(fmt="nih_txt", objects=objs, declared_n=n, h=h, w=w, bad=bad)


HASH_EXIF = False  # set by --hash-apply-exif
DEGENERATE = collections.Counter()  # zero-width/height YOLO boxes dropped
CLASS_MAP = {}   # filled from --classes, e.g. {0: "parasite", 1: "wbc"}


def try_yolo(lines):
    rows = [toks(l) for l in lines if l.strip()]
    if not rows:  # empty YOLO label file = background image
        return dict(fmt="yolo", objects=[])
    objs = []
    for t in rows:
        if len(t) not in (5, 6) or not all(NUM.match(x) for x in t):
            return None
        c = int(float(t[0]))
        cx, cy, w, h = (float(x) for x in t[1:5])
        if not (0 <= cx <= 1.5 and 0 <= cy <= 1.5 and 0 <= w <= 1.5 and 0 <= h <= 1.5):
            return None
        if w == 0 or h == 0:  # degenerate (line-like) box: drop it, count it
            DEGENERATE[CLASS_MAP.get(c, f"cls_{c}")] += 1
            continue
        objs.append(dict(cls=CLASS_MAP.get(c, f"cls_{c}"), cx=cx, cy=cy, wn=w, hn=h))
    return dict(fmt="yolo", objects=objs)


def try_voc(p):
    root = ET.parse(p).getroot()
    if root.tag != "annotation":
        return None
    size = root.find("size")
    w = h = None
    if size is not None:
        w = int(float(size.findtext("width", "0")))
        h = int(float(size.findtext("height", "0")))
    objs = []
    for o in root.findall("object"):
        bb = o.find("bndbox")
        if bb is None:
            continue
        x0, y0, x1, y1 = (float(bb.findtext(k, "0")) for k in ("xmin", "ymin", "xmax", "ymax"))
        objs.append(dict(cls=o.findtext("name", "?"), cx=(x0 + x1) / 2, cy=(y0 + y1) / 2,
                         wpx=x1 - x0, hpx=y1 - y0))
    return dict(fmt="voc", objects=objs, w=w, h=h)


def try_coco(p):
    d = json.loads(p.read_text(errors="ignore"))
    if not isinstance(d, dict) or "images" not in d or "annotations" not in d:
        return None
    cats = {c["id"]: c.get("name", str(c["id"])) for c in d.get("categories", [])}
    imgs = {i["id"]: i for i in d["images"]}
    per = {i: [] for i in imgs}
    for a in d["annotations"]:
        if "bbox" not in a or a.get("image_id") not in per:
            continue
        x, y, w, h = a["bbox"]
        per[a["image_id"]].append(dict(cls=cats.get(a["category_id"], str(a["category_id"])),
                                       cx=x + w / 2, cy=y + h / 2, wpx=w, hpx=h))
    return [(Path(im["file_name"]).stem,
             dict(fmt="coco", objects=per[i], w=im.get("width"), h=im.get("height")))
            for i, im in imgs.items()]


def try_csv(p):
    with open(p, newline="", errors="ignore") as f:
        r = csv.DictReader(f)
        if not r.fieldnames:
            return None
        low = {c.strip().lower(): c for c in r.fieldnames}
        key = next((low[k] for k in low if "image" in k or "file" in k), None)
        if key is None:
            return None
        clsc = next((low[k] for k in low if k in ("class", "label", "category", "name")), None)
        per = collections.defaultdict(list)
        for row in r:
            stem = Path(str(row.get(key, "")).strip()).stem
            if not stem:
                continue
            o = dict(cls=(row.get(clsc) or "?").strip() if clsc else "?")
            try:
                x0, y0 = float(row[low["xmin"]]), float(row[low["ymin"]])
                if "xmax" in low:
                    w, h = float(row[low["xmax"]]) - x0, float(row[low["ymax"]]) - y0
                else:
                    w, h = float(row[low["width"]]), float(row[low["height"]])
                o.update(cx=x0 + w / 2, cy=y0 + h / 2, wpx=w, hpx=h)
            except Exception:
                pass
            per[stem].append(o)
    return [(s, dict(fmt="csv", objects=[o for o in objs if o["cls"].lower() not in ("neg", "none", "")]))
            for s, objs in per.items()]


def load_annotations(ann_files):
    """Returns (per_image, stem_unique, unparsed, collisions).
    per_image is keyed by (parent folder name, file stem) for one-file-per-image formats, so two
    patients may reuse a file name without clashing; stem_unique maps a stem to its annotation
    only when that stem occurs once in the whole dataset (used when image and annotation
    folders do not share names, e.g. images/ and labels/)."""
    per_image, unparsed, collisions = {}, [], 0

    def add(key, a):
        nonlocal collisions
        if key in per_image:
            collisions += 1
        else:
            per_image[key] = a

    for p in ann_files:
        ext = p.suffix.lower()
        try:
            if ext == ".txt":
                lines = p.read_text(errors="ignore").splitlines()
                a = try_nih(lines) or try_yolo(lines)
                if a:
                    add((p.parent.name, p.stem), a)
                else:
                    unparsed.append(str(p))
            elif ext == ".xml":
                a = try_voc(p)
                add((p.parent.name, p.stem), a) if a else unparsed.append(str(p))
            elif ext == ".json":
                res = try_coco(p)
                if res:
                    for stem, a in res:
                        add(("*", stem), a)
                else:
                    unparsed.append(str(p))
            elif ext == ".csv":
                res = try_csv(p)
                if res:
                    for stem, a in res:
                        add(("*", stem), a)
                else:
                    unparsed.append(str(p))
        except Exception as e:
            unparsed.append(f"{p}: {e}")
    cnt = collections.Counter(k[1] for k in per_image)
    stem_unique = {k[1]: a for k, a in per_image.items() if cnt[k[1]] == 1}
    return per_image, stem_unique, unparsed, collisions


def find_ann(per_image, stem_unique, p):
    return (per_image.get((p.parent.name, p.stem)) or per_image.get(("*", p.stem))
            or per_image.get((p.parent.parent.name, p.stem))   # images in <patient>/tiled/, labels in <patient>/
            or stem_unique.get(p.stem))


# ------------------------------------------------------------ helpers
def median(xs):
    return statistics.median(xs) if xs else None


def pct(xs, q):
    if not xs:
        return None
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * (len(xs) - 1)))]


def obj_size(o, raw_w, raw_h):
    if o.get("r"):
        return 2 * o["r"]
    if "wpx" in o:
        return (o["wpx"] * o["hpx"]) ** 0.5
    if "wn" in o:
        return (o["wn"] * raw_w * o["hn"] * raw_h) ** 0.5
    return None


def near_dups(rows, thr, limit=20000):
    hs = [(i, int(r["hash"], 16)) for i, r in enumerate(rows) if r["hash"]]
    if len(hs) > limit:
        return None
    pairs = []
    for a in range(len(hs)):
        ia, ha = hs[a]
        for b in range(a + 1, len(hs)):
            ib, hb = hs[b]
            if popcount(ha ^ hb) <= thr:
                pairs.append((ia, ib))
    return pairs


def bad_line_reason(path):
    """Why a .txt label file was not understood: returns (category, first offending line)."""
    try:
        lines = [l for l in Path(path).read_text(errors="ignore").splitlines() if l.strip()]
    except Exception as e:
        return "unreadable", str(e)
    for l in lines:
        t = toks(l)
        if len(t) not in (5, 6):
            return f"{len(t)} columns", l[:80]
        if not all(NUM.match(x) for x in t):
            return "non-numeric", l[:80]
        cx, cy, w, h = (float(x) for x in t[1:5])
        if not (0 <= cx <= 1.5 and 0 <= cy <= 1.5 and 0 < w <= 1.5 and 0 < h <= 1.5):
            return "values out of range", l[:80]
    return "other", ""


def orient_of(p):
    try:
        with Image.open(p) as im:
            return im.getexif().get(274, 1)
    except Exception:
        return None


# -------------------------------------------------------------- audit
def check_root(root):
    if not root.is_dir():
        sys.exit(f"ERROR: folder not found: {root}\n"
                 "Use the full path, for example C:\\Users\\User\\Desktop\\datasets\\ThickBloodSmears_150 "
                 "(%USERPROFILE% only works in Command Prompt, not in PowerShell).")


def run_audit(args):
    global HASH_EXIF
    HASH_EXIF = bool(getattr(args, 'hash_apply_exif', False))
    root = Path(args.root)
    check_root(root)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    imgs, anns = [], []
    for dp, _, fn in os.walk(root):
        for f in fn:
            p = Path(dp) / f
            ext = p.suffix.lower()
            if ext in IMG_EXT:
                imgs.append(p)
            elif ext in ANN_EXT:
                anns.append(p)
    if not imgs:
        sys.exit(f"ERROR: no image files found under {root}. Check the path.")
    imgs.sort()
    if args.limit:
        imgs = imgs[: args.limit]
    per_image, stem_unique, unparsed, collisions = load_annotations(sorted(anns))
    used = set()

    rows, unreadable = [], []
    for p in imgs:
        rel = p.relative_to(root)
        parts = rel.parts
        if args.group_depth is not None and len(parts) > args.group_depth + 1:
            group = parts[args.group_depth]
        else:
            group = p.parent.name
        try:
            info = image_info(p, not args.no_hash)
        except Exception as e:
            unreadable.append(f"{rel}: {e}")
            continue
        a = find_ann(per_image, stem_unique, p)
        if a is not None:
            used.add(id(a))
        counts = collections.Counter(o["cls"] for o in a["objects"]) if a else collections.Counter()
        dimchk, oob, cntchk = "", "", ""
        if a and a.get("fmt") == "nih_txt":
            if (a["h"], a["w"]) == (info["raw_h"], info["raw_w"]):
                dimchk = "matches_raw"
            elif (a["h"], a["w"]) == (info["raw_w"], info["raw_h"]):
                dimchk = "matches_transposed"   # same size, other order (expected when the EXIF flag is 6)
            else:
                dimchk = "mismatch"
            cntchk = "ok" if a["declared_n"] == len(a["objects"]) else "header_count_differs"
        if a:
            pix = [o for o in a["objects"] if "cx" in o and "wn" not in o]
            oob = sum(1 for o in pix if not (0 <= o["cx"] <= info["raw_w"] and 0 <= o["cy"] <= info["raw_h"])) if pix else 0
        sizes = [s for s in (obj_size(o, info["raw_w"], info["raw_h"]) for o in (a["objects"] if a else [])) if s]
        by_cls_sz = collections.defaultdict(list)
        for o in (a["objects"] if a else []):
            sz = obj_size(o, info["raw_w"], info["raw_h"])
            if sz:
                by_cls_sz[o["cls"]].append(sz)
        class_px = {k: round(median(v), 1) for k, v in by_cls_sz.items()}
        rows.append(dict(
            path=str(rel), group=group, ext=p.suffix.lower(), raw_w=info["raw_w"], raw_h=info["raw_h"],
            orientation=info["orientation"], make=info["make"], model=info["model"],
            datetime=info["datetime"], date=info["datetime"][:10].replace(":", "-"), session=info["datetime"][:13].replace(":", "-"),
            hash=info["hash"], has_annotation=int(a is not None), ann_fmt=(a or {}).get("fmt", ""),
            n_objects=len(a["objects"]) if a else "", class_counts=json.dumps(dict(counts)),
            median_obj_px=round(median(sizes), 1) if sizes else "", class_px=json.dumps(class_px), nih_dim_check=dimchk,
            nih_count_check=cntchk, declared_n=(a or {}).get("declared_n", ""), objects_out_of_raw_bounds=oob,
            shapes=json.dumps(dict(collections.Counter(f'{o["cls"]}:{str(o.get("shape","box")).lower()}' for o in a["objects"]))) if a else ""))

    with open(out / f"{args.name}_images.csv", "w", newline="") as f:
        if rows:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    # ---- summary
    S = {"name": args.name, "root": str(root), "n_images": len(rows), "n_image_files_unreadable": len(unreadable),
         "n_annotation_files_seen": len(anns), "n_annotation_files_unparsed": len(unparsed),
         "annotation_stem_collisions": collisions}
    S["extensions"] = dict(collections.Counter(r["ext"] for r in rows))
    S["dimensions_top"] = collections.Counter(f'{r["raw_w"]}x{r["raw_h"]}' for r in rows).most_common(5)
    S["orientation_tags"] = dict(collections.Counter(r["orientation"] for r in rows))
    S["devices_top"] = collections.Counter(f'{r["make"]} {r["model"]}'.strip() or "(no EXIF)" for r in rows).most_common(5)
    dates = sorted({r["date"] for r in rows if r["date"]})
    S["distinct_dates"] = len(dates)
    S["date_range"] = [dates[0], dates[-1]] if dates else []
    gcount = collections.Counter(r["group"] for r in rows)
    sizes_g = list(gcount.values())
    S["n_groups"] = len(gcount)
    S["images_per_group"] = dict(min=min(sizes_g, default=None), median=median(sizes_g), max=max(sizes_g, default=None))
    S["largest_groups"] = gcount.most_common(5)
    S["images_with_annotation"] = sum(r["has_annotation"] for r in rows)
    S["images_without_annotation"] = len(rows) - S["images_with_annotation"]
    S["annotation_stems_without_image"] = len([a for a in per_image.values() if id(a) not in used]) if not args.limit else None
    S["nih_count_check"] = dict(collections.Counter(r["nih_count_check"] for r in rows if r["nih_count_check"]))
    S["images_with_objects_outside_raw_image"] = sum(1 for r in rows if r["objects_out_of_raw_bounds"] not in ("", 0))
    shp = collections.Counter()
    for r in rows:
        if r["shapes"]:
            shp.update(json.loads(r["shapes"]))
    S["object_shapes_by_class"] = dict(shp)
    S["annotation_formats"] = dict(collections.Counter(a["fmt"] for a in per_image.values()))
    cls_tot = collections.Counter()
    for r in rows:
        cls_tot.update(json.loads(r["class_counts"]))
    S["objects_by_class"] = dict(cls_tot)
    cpx = collections.defaultdict(list)
    for r in rows:
        for k, v in json.loads(r["class_px"]).items():
            cpx[k].append(v)
    S["median_box_size_px_by_class"] = {k: round(median(v), 1) for k, v in sorted(cpx.items())}
    ann_rows = [r for r in rows if r["has_annotation"]]
    zero = [r for r in ann_rows if r["n_objects"] == 0]
    S["annotated_images_with_zero_objects"] = len(zero)
    nobj = [r["n_objects"] for r in ann_rows]
    S["objects_per_image"] = dict(median=median(nobj), p10=pct(nobj, 0.1), p90=pct(nobj, 0.9))
    msz = [r["median_obj_px"] for r in rows if r["median_obj_px"] != ""]
    S["median_object_size_px"] = dict(median=median(msz), p10=pct(msz, 0.1), p90=pct(msz, 0.9))
    S["nih_dim_check"] = dict(collections.Counter(r["nih_dim_check"] for r in rows if r["nih_dim_check"]))
    bad_lines = sum(a.get("bad", 0) for a in per_image.values())
    S["nih_unparsed_object_lines"] = bad_lines

    dup_info = None
    if not args.no_hash:
        pairs = near_dups(rows, args.hash_threshold)
        if pairs is None:
            dup_info = {"skipped": "more than 20000 images"}
        else:
            same = [p for p in pairs if rows[p[0]]["group"] == rows[p[1]]["group"]]
            cross = [p for p in pairs if rows[p[0]]["group"] != rows[p[1]]["group"]]
            dup_info = dict(pairs_total=len(pairs), same_group=len(same), across_groups=len(cross),
                            examples_across_groups=[[rows[a]["path"], rows[b]["path"]] for a, b in cross[:5]])
            # clusters = connected components of near-duplicate pairs (images that must stay on the same side of a split)
            parent = list(range(len(rows)))

            def find(x):
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x
            for a_, b_ in pairs:
                ra, rb = find(a_), find(b_)
                if ra != rb:
                    parent[rb] = ra
            comp = collections.defaultdict(list)
            for i in range(len(rows)):
                comp[find(i)].append(i)
            ids = {root_: k for k, root_ in enumerate(sorted(comp, key=lambda r_: -len(comp[r_])))}
            with open(out / f"{args.name}_clusters.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["path", "cluster_id", "cluster_size"])
                for root_, members in comp.items():
                    for i in members:
                        w.writerow([rows[i]["path"], ids[root_], len(members)])
            multi = [m for m in comp.values() if len(m) > 1]
            dup_info["clusters"] = dict(n_clusters=len(comp), n_multi_image_clusters=len(multi),
                                        images_in_multi_image_clusters=sum(len(m) for m in multi),
                                        largest_cluster=max((len(m) for m in comp.values()), default=0))
    S["near_duplicates"] = dup_info

    flags = []
    if S["n_groups"] <= 1:
        flags.append("Only one group found: no patient/slide structure from folders. Check filenames or use --group-depth.")
    if S["images_without_annotation"]:
        flags.append(f'{S["images_without_annotation"]} images have no matched annotation file. For NIH/NLM this is by design (annotation stops once 200 WBCs are counted): they are NOT confirmed negatives and must be excluded from false-positive evaluation. For other datasets: negatives, or unmatched names?')
    if S["annotation_stems_without_image"]:
        flags.append(f'{S["annotation_stems_without_image"]} annotation entries have no image of the same name.')
    if zero:
        flags.append(f"{len(zero)} annotated images contain zero objects: do NOT assume they are confirmed negatives.")
    if any(k not in (1, "1") for k in S["orientation_tags"]):
        flags.append(f'EXIF orientation tags other than 1 present: {S["orientation_tags"]}. NIH/NLM README: read images IGNORING the flag (Pillow does by default; OpenCV rotates unless cv2.IMREAD_IGNORE_ORIENTATION). Other datasets: decide by overlay.')
    chk = S["nih_dim_check"]
    if chk.get("mismatch"):
        flags.append(f"NIH annotation header size matches neither the raw image size nor its transpose for some files: {chk}.")
    if S["nih_count_check"].get("header_count_differs"):
        flags.append(f'{S["nih_count_check"]["header_count_differs"]} NIH files: header object count differs from the number of lines.')
    if S["images_with_objects_outside_raw_image"]:
        flags.append(f'{S["images_with_objects_outside_raw_image"]} images have annotation points outside the raw pixel area: wrong coordinate frame (rotation?).')
    if bad_lines:
        flags.append(f"{bad_lines} NIH annotation lines could not be parsed: open one file and check column positions.")
    if unparsed:
        flags.append(f"{len(unparsed)} annotation-like files were not understood (first: {unparsed[:3]}). See {args.name}_unparsed.csv for the reason of each.")
    if unreadable:
        flags.append(f"{len(unreadable)} image files could not be opened (first: {unreadable[:3]}).")
    if collisions:
        flags.append(f"{collisions} annotation file/row sets share an image name: matching may be ambiguous.")
    if dup_info and dup_info.get("across_groups"):
        flags.append(f'{dup_info["across_groups"]} near-duplicate image pairs span DIFFERENT groups: possible leakage.')
    if S["distinct_dates"] == 1 and rows:
        flags.append("All images share one EXIF date: acquisition may be homogeneous (or EXIF stripped).")
    if not S["devices_top"] or S["devices_top"][0][0] == "(no EXIF)":
        flags.append("No device EXIF: record the acquisition device from the dataset paper instead.")
    if DEGENERATE:
        S["degenerate_boxes_dropped"] = dict(DEGENERATE)
        flags.append(f"{sum(DEGENERATE.values())} zero-width/height boxes were dropped: {dict(DEGENERATE)}.")
    S["flags"] = flags
    if unparsed:
        reasons = []
        for u in unparsed:
            pth = u.split(": ")[0] if not Path(u).exists() else u
            cat, line = bad_line_reason(pth) if str(pth).lower().endswith(".txt") else ("not a .txt", "")
            reasons.append((pth, cat, line))
        with open(out / f"{args.name}_unparsed.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["file", "reason", "first_offending_line"])
            w.writerows(reasons)
        S["unparsed_reason_counts"] = dict(collections.Counter(r[1] for r in reasons))
    grp = {}
    for r in rows:
        g = grp.setdefault(r["group"], dict(group=r["group"], images=0, annotated=0, unannotated=0, wbc=0, parasite=0))
        g["images"] += 1
        g["annotated" if r["has_annotation"] else "unannotated"] += 1
        cc = json.loads(r["class_counts"])
        g["wbc"] += cc.get("wbc", 0)
        g["parasite"] += cc.get("parasite", 0)
    with open(out / f"{args.name}_groups.csv", "w", newline="") as f:
        if grp:
            w = csv.DictWriter(f, fieldnames=list(next(iter(grp.values())).keys()))
            w.writeheader()
            w.writerows(grp.values())

    with open(out / f"{args.name}_summary.json", "w") as f:
        json.dump(S, f, indent=2, default=str)
    lines = [f"# Audit report: {args.name}", f"Root: `{root}`", ""]
    for k, v in S.items():
        if k != "flags":
            lines.append(f"- **{k}**: {v}")
    lines += ["", "## Flags"] + ([f"- {x}" for x in flags] or ["- none"])
    (out / f"{args.name}_report.md").write_text("\n".join(lines))
    print("\n".join(lines))
    print(f"\nWrote {out}/{args.name}_images.csv, _summary.json, _report.md")


# ------------------------------------------------------------ compare
def run_compare(args):
    out = Path(args.out)
    data, summ = {}, {}
    for n in args.names:
        with open(out / f"{n}_images.csv", newline="") as f:
            data[n] = list(csv.DictReader(f))
        summ[n] = json.loads((out / f"{n}_summary.json").read_text())
    md = ["# Cross-dataset comparison", "", "| field | " + " | ".join(args.names) + " |",
          "|---|" + "---|" * len(args.names)]
    for key in ["n_images", "n_groups", "images_per_group", "dimensions_top", "orientation_tags", "devices_top",
                "date_range", "objects_by_class", "median_object_size_px", "images_without_annotation",
                "annotated_images_with_zero_objects"]:
        md.append(f"| {key} | " + " | ".join(str(summ[n].get(key)) for n in args.names) + " |")
    md += ["", "## Cross-dataset near-duplicates (leakage check)"]
    names = args.names
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            A = [(r["path"], int(r["hash"], 16)) for r in data[names[i]] if r["hash"]]
            B = [(r["path"], int(r["hash"], 16)) for r in data[names[j]] if r["hash"]]
            if len(A) * len(B) > 50_000_000:
                md.append(f"- {names[i]} vs {names[j]}: skipped (too large)")
                continue
            hits = [(pa, pb) for pa, ha in A for pb, hb in B if popcount(ha ^ hb) <= args.hash_threshold]
            md.append(f"- {names[i]} vs {names[j]}: {len(hits)} near-duplicate pairs"
                      + (f"; examples: {hits[:3]}" if hits else ""))
    (out / "compare.md").write_text("\n".join(md))
    print("\n".join(md))


def run_overlay(args):
    """Contact sheets of random annotated images with annotations drawn, for the manual alignment check.
    Images are opened with Pillow WITHOUT applying the EXIF orientation flag (NIH/NLM README)."""
    import random
    from PIL import ImageDraw
    root, out = Path(args.root), Path(args.out)
    check_root(root)
    out.mkdir(parents=True, exist_ok=True)
    imgs, anns = [], []
    for dp, _, fn in os.walk(root):
        for f in fn:
            p = Path(dp) / f
            (imgs if p.suffix.lower() in IMG_EXT else anns if p.suffix.lower() in ANN_EXT else []).append(p)
    per_image, stem_unique, _, _ = load_annotations(sorted(anns))
    pairs = [(p, find_ann(per_image, stem_unique, p)) for p in sorted(imgs)]
    pairs = [(p, a) for p, a in pairs if a and a["objects"]]
    if args.orientation:
        pairs = [(p, a) for p, a in pairs if orient_of(p) == args.orientation]
        print(f"{len(pairs)} annotated images with EXIF orientation {args.orientation}")
    rnd = random.Random(args.seed)
    pick = rnd.sample(pairs, min(args.n, len(pairs)))
    col = {"parasite": (255, 0, 0), "wbc": (0, 90, 255)}
    per, tw = 6, 640
    sheets, rows_csv = [], []
    for si in range(0, len(pick), per):
        tiles = []
        for k, (p, a) in enumerate(pick[si:si + per]):
            with Image.open(p) as im:
                if args.apply_exif:
                    im = ImageOps.exif_transpose(im)
                im = im.convert("RGB")
            d = ImageDraw.Draw(im)
            rad = max(im.size) * 0.012
            W, H = im.size
            lw = max(3, int(max(im.size) / 400))
            for o in a["objects"]:
                c = col.get(o["cls"], (0, 200, 0))
                if "wn" in o:   # YOLO box, normalized to the image
                    d.rectangle([(o["cx"] - o["wn"] / 2) * W, (o["cy"] - o["hn"] / 2) * H,
                                 (o["cx"] + o["wn"] / 2) * W, (o["cy"] + o["hn"] / 2) * H], outline=c, width=lw)
                else:
                    r = o.get("r") or rad
                    d.ellipse([o["cx"] - r, o["cy"] - r, o["cx"] + r, o["cy"] + r], outline=c, width=lw)
            sc = tw / im.size[0]
            im = im.resize((tw, int(im.size[1] * sc)))
            ImageDraw.Draw(im).rectangle([0, 0, 52, 34], fill=(255, 255, 255))
            ImageDraw.Draw(im).text((6, 8), f"#{si + k + 1}", fill=(0, 0, 0))
            tiles.append(im)
            rows_csv.append([si + k + 1, str(p.relative_to(root)), "", ""])
        h = max(t.size[1] for t in tiles)
        sheet = Image.new("RGB", (tw * 3, h * 2), "white")
        for k, t in enumerate(tiles):
            sheet.paste(t, ((k % 3) * tw, (k // 3) * h))
        fn = out / f"{args.name}_overlay_{si // per + 1:02d}.jpg"
        sheet.save(fn, quality=85)
        sheets.append(fn)
    with open(out / f"{args.name}_overlay_scores.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["number", "image", "reviewer1_ok(1/0)", "reviewer2_ok(1/0)"])
        w.writerows(rows_csv)
    print(f"seed={args.seed}; {len(pick)} images; sheets: {[str(x) for x in sheets]}")
    print(f"Score each numbered image in {out}/{args.name}_overlay_scores.csv (1 = centres sit on parasites/WBCs).")


def run_crops(args):
    """Full-resolution crops around random annotated PARASITES (raw | annotated side by side), for the
    parasite-level alignment check. Images are read ignoring the EXIF orientation flag (NIH/NLM README)."""
    import random
    from PIL import ImageDraw
    root, out = Path(args.root), Path(args.out)
    check_root(root)
    out.mkdir(parents=True, exist_ok=True)
    imgs, anns = [], []
    for dp, _, fn in os.walk(root):
        for f in fn:
            p = Path(dp) / f
            (imgs if p.suffix.lower() in IMG_EXT else anns if p.suffix.lower() in ANN_EXT else []).append(p)
    per_image, stem_unique, _, _ = load_annotations(sorted(anns))
    items = []
    for p in sorted(imgs):
        a = find_ann(per_image, stem_unique, p)
        if a and any(o["cls"] == "parasite" for o in a["objects"]) and (not args.orientation or orient_of(p) == args.orientation):
            items.append((p, a))
    rnd = random.Random(args.seed)
    # pick a random patient group first, then a random image and parasite, so dense patients do not dominate
    by_group = collections.defaultdict(list)
    for p, a in items:
        by_group[p.parent.name].append((p, a))
    groups = sorted(by_group)
    picks = []
    for _ in range(args.n):
        p, a = rnd.choice(by_group[rnd.choice(groups)])
        o = rnd.choice([o for o in a["objects"] if o["cls"] == "parasite"])
        picks.append((p, o))
    cell, cols = 300, 3
    sheets, rows_csv, tiles = [], [], []
    for k, (p, o) in enumerate(picks, 1):
        with Image.open(p) as im:
            if args.apply_exif:
                im = ImageOps.exif_transpose(im)
            im = im.convert("RGB")
            W, H = im.size
            if "wn" in o:   # YOLO box
                cx, cy = o["cx"] * W, o["cy"] * H
                bw, bh = o["wn"] * W, o["hn"] * H
                half = max(100, int(1.5 * max(bw, bh)))
            else:
                cx, cy = o["cx"], o["cy"]
                bw = bh = 2 * (o.get("r") or 20)
                half = 100
            box = (int(cx - half), int(cy - half), int(cx + half), int(cy + half))
            raw = im.crop(box)
        ann = raw.copy()
        d = ImageDraw.Draw(ann)
        if "wn" in o:
            d.rectangle([half - bw / 2, half - bh / 2, half + bw / 2, half + bh / 2], outline=(255, 0, 0), width=2)
        else:
            r = bw / 2
            d.ellipse([half - r, half - r, half + r, half + r], outline=(255, 0, 0), width=2)
        pair = Image.new("RGB", (cell * 2 + 6, cell + 30), "white")
        pair.paste(raw.resize((cell, cell), Image.LANCZOS), (0, 30))
        pair.paste(ann.resize((cell, cell), Image.LANCZOS), (cell + 6, 30))
        ImageDraw.Draw(pair).text((4, 8), f"#{k}  raw | annotated", fill=(0, 0, 0))
        tiles.append(pair)
        rows_csv.append([k, str(p.relative_to(root)), round(cx), round(cy), "", ""])
    per = cols * 4
    for si in range(0, len(tiles), per):
        chunk = tiles[si:si + per]
        tw_, th_ = chunk[0].size
        rows_n = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (tw_ * cols, th_ * rows_n), "white")
        for k, t in enumerate(chunk):
            sheet.paste(t, ((k % cols) * tw_, (k // cols) * th_))
        fn = out / f"{args.name}_crops_{si // per + 1:02d}.jpg"
        sheet.save(fn, quality=88)
        sheets.append(fn)
    with open(out / f"{args.name}_crops_scores.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["number", "image", "x", "y", "reviewer1_on_parasite(1/0)", "reviewer2_on_parasite(1/0)"])
        w.writerows(rows_csv)
    print(f"seed={args.seed}; {len(picks)} parasite crops; sheets: {[str(x) for x in sheets]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("audit")
    a.add_argument("--name", required=True)
    a.add_argument("--classes", default="", help="YOLO class names, e.g. 0=parasite,1=wbc")
    a.add_argument("--root", required=True)
    a.add_argument("--out", default="audit_out")
    a.add_argument("--group-depth", type=int, default=None)
    a.add_argument("--no-hash", action="store_true")
    a.add_argument("--hash-threshold", type=int, default=12)
    a.add_argument("--hash-apply-exif", action="store_true", help="apply EXIF rotation before hashing (use for Ghana)")
    a.add_argument("--limit", type=int, default=0)
    o = sub.add_parser("overlay")
    o.add_argument("--name", required=True)
    o.add_argument("--classes", default="", help="YOLO class names, e.g. 0=parasite,1=wbc")
    o.add_argument("--root", required=True)
    o.add_argument("--out", default="audit_out")
    o.add_argument("--n", type=int, default=50)
    o.add_argument("--seed", type=int, default=1)
    o.add_argument("--orientation", type=int, default=0, help="only use images whose EXIF orientation flag equals this (1, 3, 6, 8)")
    o.add_argument("--apply-exif", action="store_true", help="rotate images by their EXIF flag before drawing (test only if raw overlays look rotated)")
    k = sub.add_parser("crops")
    k.add_argument("--name", required=True)
    k.add_argument("--classes", default="", help="YOLO class names, e.g. 0=parasite,1=wbc")
    k.add_argument("--root", required=True)
    k.add_argument("--out", default="audit_out")
    k.add_argument("--n", type=int, default=36)
    k.add_argument("--seed", type=int, default=1)
    k.add_argument("--orientation", type=int, default=0, help="only use images whose EXIF orientation flag equals this (1, 3, 6, 8)")
    k.add_argument("--apply-exif", action="store_true", help="rotate images by their EXIF flag before drawing (test only if raw overlays look rotated)")
    c = sub.add_parser("compare")
    c.add_argument("--out", default="audit_out")
    c.add_argument("--hash-threshold", type=int, default=12)
    c.add_argument("names", nargs="+")
    args = ap.parse_args()
    if getattr(args, "classes", ""):
        for kv in args.classes.split(","):
            kk, vv = kv.split("=")
            CLASS_MAP[int(kk)] = vv.strip().lower()
    {"audit": run_audit, "overlay": run_overlay, "crops": run_crops, "compare": run_compare}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
