# Code

Scripts are kept with version numbers because each audit report records which version produced it.
Git history also keeps every change, so from the next milestone on we can switch to one file per tool.

| Script | Purpose |
|---|---|
| `audit_malaria_v1.py` | Original audit script (the file first named `audit_malaria.py`). Used for the first NIH/NLM runs. |
| `audit_malaria_v2.py` | Audit used for the NIH/NLM sets (annotation parsing, overlays, crops, per-class sizes, `--classes`, `--apply-exif`). |
| `audit_malaria_v3.py` | Adds sessions, unparsed-label reasons, hash clusters, `--orientation` filter. |
| `audit_malaria_v4.py` | Adds tolerance for zero-size YOLO boxes (dropped and counted). Used for the Ghana audit. |
| `audit_malaria_v5.py` | Adds `--hash-apply-exif` (hash the upright picture). Off by default, so NIH results are unchanged. |
| `find_dups_v1.py` | Shift-tolerant near-duplicate finder (ORB features + RANSAC). Replaces the hash for Ghana. |
| `recluster_v1.py` | Re-clusters the duplicate pairs at different strictness, without re-matching. |
| `view_pair.py` | Side-by-side and difference image of two photos (mean difference below about 4 = same photograph). |
| `make_manifest_v1.py` | File manifest with SHA-256 for a dataset folder. |

The audit scripts never modify the data. They read headers and annotations and write reports.

Setup (PowerShell):

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
