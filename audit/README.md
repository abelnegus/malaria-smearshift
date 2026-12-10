# Audit outputs

The reports live here. Keep these file types:
`*_report.md`, `*_summary.json`, `*_images.csv`, `*_clusters.csv`, `*_unparsed.csv`, `dups_*.csv`,
`dups_summary.json`, `compare.md`. Overlay and crop sheets (`.jpg`) are ignored by `.gitignore` on purpose,
because a dataset's license may not allow redistributing its images.

Layout:

```
audit/
  nih150/            NIH/NLM Thick_Smears_150 (report, summary, CSVs)
  nih150_checks/     overlay and crop scores for NIH150
  nih_uninf/         NIH/NLM uninfected
  nih_uninf_checks/  overlay scores for the uninfected set
  compare/           cross-dataset comparison (inputs are copies of the NIH CSVs)
  ghana_v4/          Ghana audit, hash clusters (v4)
  ghana_v5/          Ghana audit, hash on upright images (v5)
  ghana_dups/        Ghana feature-matched duplicate clusters (current grouping)
  ghana_checks/      orientation experiments, 50-image gate, 96-crop review set
  archive/           superseded runs kept for the record
    ghana_first_run/   first Ghana run (no clusters, no unparsed-file reasons)
    ghana_v3/          run that exposed 89 unparsed label files (zero-size boxes)
```

Every decision in `docs/decision_log.md` names the script version and the command that produced its numbers.
