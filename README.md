# malaria-smearshift

**Quality-Aware Training for Reliable Malaria Parasite Detection Across Microscopy Image Sources**

BSc final-year thesis project. We study whether a YOLOv12n detector for *Plasmodium falciparum* in thick blood smears
stays reliable when the images come from a different microscope-camera setup, and whether quality-aware training helps.

**Authors:** Abel Negus, Yohannes Mulugeta  
**Advisor:** Dr. Biniam Tadesse  
**Status:** proposal accepted (9 November 2026); Milestone 1, the dataset audit, is in progress. See [docs/milestones.md](docs/milestones.md).

> **Research prototype.** This is an academic study of model reliability. It is not a diagnostic tool or a medical device,
> and nothing here should be used for clinical decisions.

---

## 1. The problem

Detection models for malaria microscopy often report excellent results on the data they were built on, then lose accuracy on
images from another laboratory, microscope, stain or phone camera. In low-resource settings, phone-on-microscope capture makes
this variation especially large: exposure, focus, color cast, field of view and resolution all change from one setup to the next.
Published evaluations mostly use one source, or split images randomly, so repeated shots of the same field can end up on both
sides of the split and inflate the results.

## 2. Research question

> Does quality-aware training make a thick-smear parasite detector more reliable on an **unseen image source**, compared with
> standard training and with a stain-normalization comparator, at a fixed false-positive rate?

"Reliable" here means two things together: the detector still finds parasites (recall), and it does not flood the image with
false alarms (false positives per image), measured on images from a source it never trained on.

## 3. Model

**YOLOv12n** (the nano variant of the YOLOv12 detector family), fine-tuned for a single class, *parasite*.

Parasites are small: about 42 px in NIH/NLM images and about 51 px in Ghana images, in photographs roughly 4,000 px wide.
Whether to train on tiles or crops, or on resized full images, is decided by a timing pilot in month 1, before the main runs.

<!-- Note: YOLOv12 / Ultralytics code is under AGPL-3.0 (verify). Check the license before releasing training code that depends on it. -->

## 4. Roadmap

| Phase | Content | Status |
|---|---|---|
| Milestone 1 | Dataset audit and compatibility check, decision log | In progress |
| Timing pilot | Tiling or crop decision for small parasites in large images | Planned (needs GPU) |
| Splits | Patient- and cluster-level split manifests per dataset | Planned |
| Training | Arms A0, A1, A2, C1; both swap directions; 3 seeds | Planned (needs GPU) |
| Evaluation | Frozen-threshold recall and FP/image, paired bootstrap, Sudan external test | Planned |
| Thesis and release | Write-up, public repository, archived release | Planned |

## 5. Repository layout

| Folder | Contents |
|---|---|
| `docs/decision_log.md` | One entry per dataset: use, use with limitation, or exclude, with the evidence |
| `docs/dataset_cards/` | Source, license, structure and known problems for each dataset |
| `docs/milestones.md` | Milestone status |
| `audit/` | Audit reports and summaries (`.md`, `.json`, `.csv`) and the exact commands that produced them |
| `code/` | Audit and duplicate-detection scripts (numbered versions) |
| `data/` | Pointers and file manifests only. **No dataset images are stored here.** |

## 6. Reproducing an audit

1. Download each dataset from its original source (see its card in `docs/dataset_cards/`) and keep it **outside** this repository,
   for example under `C:\datasets`.
2. Check your copy against the manifest in `data/manifests/` (made with `code/make_manifest_v1.py`).
3. Set up the environment: Python 3.12.4, then `pip install -r requirements.txt` inside a virtual environment.
4. Run the commands in [audit/COMMANDS.md](audit/COMMANDS.md).

## 7. Data, ethics and licenses

- All datasets are public and keep their own licenses. They are never redistributed here. Please cite the original dataset papers
  listed in each dataset card.
- This project uses only existing public data and collects no new patient data.
- Our code is released under the MIT license (see `LICENSE`).

## 8. Citation

See [`CITATION.cff`](CITATION.cff).