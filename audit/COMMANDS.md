# Commands used (PowerShell, run from `C:\thesis`)

## Lacuna Ghana (thick)

```
python code\audit_malaria_v4.py audit --name ghana --root "C:\datasets\Ghana\Thick" --out audit\ghana_v4 --classes 0=parasite,1=wbc
python code\audit_malaria_v5.py audit --name ghana --root "C:\datasets\Ghana\Thick" --out audit\ghana_v5 --classes 0=parasite,1=wbc --hash-apply-exif
python code\find_dups_v1.py --images "C:\datasets\Ghana\Thick\images" --out audit\ghana_dups
python code\recluster_v1.py --dir audit\ghana_dups
python code\audit_malaria_v4.py overlay --name ghana --root "C:\datasets\Ghana\Thick" --out audit\ghana_checks\gate50 --n 50 --seed 7 --classes 0=parasite,1=wbc --apply-exif
python code\audit_malaria_v4.py crops   --name ghana --root "C:\datasets\Ghana\Thick" --out audit\ghana_checks\review96 --n 96 --seed 11 --classes 0=parasite,1=wbc --apply-exif
```

## NIH/NLM Thick_Smears_150 and NIH/NLM uninfected

TODO: paste the exact commands from your PowerShell history (`Get-History | Select-Object -ExpandProperty CommandLine`),
with the script version used for each run.

## Dataset manifests

```
python code\make_manifest_v1.py --root "C:\datasets\Ghana\Thick" --out data\manifests\ghana_thick.csv
```
