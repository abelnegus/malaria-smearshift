# Decision log

Format: one entry per dataset. Decisions are **use**, **use with limitation** or **exclude**.
"Provisional" means conditions are still open. Entries are updated, never deleted.

---

## DL-001: NIH/NLM Thick_Smears_150

- **Decision:** Use (final). Recorded 2026-12-10.
- **Evidence (script `audit_malaria_v1.py`, re-run on a new PC and reproduced; regression re-run with v5 pending):**
  1,883 images in 150 patient folders; 1,830 annotated, 53 unannotated; 84,509 parasite labels, 35,449 WBC labels;
  image-size header matches the annotation header (transposed order) for all 1,830 annotated images;
  header object count agrees for 1,810 and differs for 20; 11 near-duplicate pairs, all within one patient;
  one device (Samsung SM-G930F), 29 capture dates (2017-06-07 to 2017-10-23); median parasite diameter 42.2 px.
- **Alignment check:** 50 overlay images and 36 parasite crops, read independently by the authors and by an AI-assisted second reading: all aligned.
  Thresholds used (95%, 45/50, 32/36) are to be confirmed with the advisor.
- **Rules and limitations:**
  - Labels are in the raw pixel frame: read images **ignoring** the EXIF orientation flag.
  - Parasite labels are circles (center plus a circumference point); WBCs are points.
  - Annotation stops at 200 WBCs per image, so unannotated images are **not** negatives.
  - Split by patient.
- **Reviewer:** single reviewer (authors).

---

## DL-002: NIH/NLM thick uninfected (50 patients)

- **Decision:** Use with limitation (provisional). Recorded 2026-12-10.
- **Role:** negatives.
- **Evidence (script `audit_malaria_v2.py`):** 1,141 TIFF images (4032x3024, orientation flag 1, no EXIF) in 50 patient folders (11 to 33 images each);
  27,340 WBC point labels; 7 images with zero objects; 2 within-group near-duplicate pairs.
  Overlay check by the authors: aligned.
- **Limitations and open items:**
  - 100 annotation files have no matching image. They cannot be used and are excluded through the manifest; the originals are left untouched.
    *Verify:* `images_without_annotation` = 0 and the orphan list in `orphan_annotations.txt`. Status: pending.
  - Images that are the same photograph as an image in the infected set (found by the compare step) are excluded from this set.
    *Record:* count and list from `compare.md`. Status: pending.
  - Split by patient.

---

## DL-003: Lacuna Ghana (thick), 3,045 images

- **Decision:** Use with limitations (provisional). Recorded 2026-12-10.
- **Role:** swap partner for NIH/NLM.
- **Evidence (scripts `audit_malaria_v4.py`, `find_dups_v1.py`):**
  3,045 images and 3,045 YOLO label files, no orphans, 0 unparsed after dropping 108 zero-size boxes (92 WBC, 16 parasite);
  360,884 parasite and 16,174 WBC boxes (118.5 parasites per image; 22.3 per WBC); median parasite box 51.4 px in 4096x3072 images;
  two phones (Samsung SM-A022F 2,726 images; LG-H815 319); sizes 4096x3072 (2,656), 2976x2976 (271) and others;
  2 images with zero objects.
- **Orientation rule:** apply the EXIF flag when reading **every** image (flags 6 and 3; flag 1 is unaffected). Raw reading fails the overlay check (0/12 and 0/6); upright reading passes.
- **Alignment gate:** 50 random images, 50/50 aligned with the flag applied (AI-assisted reading, one reader).
- **Duplicates:** feature matching finds 911 clusters; 2,677 of 3,045 images (88%) are in multi-image clusters; largest cluster 24.
  Stable across thresholds (911 to 1,107 clusters). The 16x16 hash found only 457 such images and missed re-shot fields.
- **Limitations and conditions:**
  1. Labels are model-assisted; label precision is **not yet measured**. Needs expert review of 96 random crops.
  2. No patient or slide IDs: split by duplicate cluster (default threshold 15), with capture date and device as a second guard. About 911 independent fields.
  3. About 7 images may be thin smears (intact red-cell mosaic): expert to confirm.
  4. License unresolved (CC0 versus CC BY 4.0, DOI 10.7910/DVN/VEADSE): record the text and date. Species not stated: unverified.
  5. Only 2 empty-label images: no negatives from Ghana.
  6. Mixed image sizes (a resize or tiling rule is needed for the 2976x2976 images). Some capture dates look like camera defaults (2015-01-01).
- **Fallback:** if label precision is very low, exclude as a primary training or test source and keep only for a limited domain-shift role.
