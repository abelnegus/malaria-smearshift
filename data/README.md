# Data

No dataset images are stored in this repository. Download each dataset from its original source
(links and licenses are in `docs/dataset_cards/`) and keep it outside the repository.

Expected local layout used in our commands:

```
C:\datasets\NIH NLM thick blood smear 150
C:\datasets\NIH-NLM-ThickBloodSmearsU
C:\datasets\Ghana\Thick\images
C:\datasets\Ghana\Thick\labels_yolo
```

`manifests/` holds one CSV per dataset (relative path, size, SHA-256), made with `code/make_manifest_v1.py`,
so a copy can be checked against the files we audited.
