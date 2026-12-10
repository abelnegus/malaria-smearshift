# Audit report: nih_uninf
Root: `C:\datasets\NIH-NLM-ThickBloodSmearsU`

- **name**: nih_uninf
- **root**: C:\datasets\NIH-NLM-ThickBloodSmearsU
- **n_images**: 1141
- **n_image_files_unreadable**: 0
- **n_annotation_files_seen**: 1241
- **n_annotation_files_unparsed**: 0
- **annotation_stem_collisions**: 0
- **extensions**: {'.tiff': 1141}
- **dimensions_top**: [('4032x3024', 1141)]
- **orientation_tags**: {1: 1141}
- **devices_top**: [('(no EXIF)', 1141)]
- **distinct_dates**: 1
- **date_range**: ['2021-03-01', '2021-03-01']
- **n_groups**: 1
- **images_per_group**: {'min': 1141, 'median': 1141, 'max': 1141}
- **largest_groups**: [('Uninfected Patients', 1141)]
- **images_with_annotation**: 1141
- **images_without_annotation**: 0
- **annotation_stems_without_image**: 100
- **nih_count_check**: {'ok': 1141}
- **images_with_objects_outside_raw_image**: 0
- **object_shapes_by_class**: {'wbc:point': 27340}
- **annotation_formats**: {'nih_txt': 1241}
- **objects_by_class**: {'wbc': 27340}
- **median_box_size_px_by_class**: {}
- **annotated_images_with_zero_objects**: 7
- **objects_per_image**: {'median': 22, 'p10': 15, 'p90': 35}
- **median_object_size_px**: {'median': None, 'p10': None, 'p90': None}
- **nih_dim_check**: {'matches_transposed': 1141}
- **nih_unparsed_object_lines**: 0
- **near_duplicates**: {'pairs_total': 2, 'same_group': 2, 'across_groups': 0, 'examples_across_groups': [], 'clusters': {'n_clusters': 1139, 'n_multi_image_clusters': 2, 'images_in_multi_image_clusters': 4, 'largest_cluster': 2}}

## Flags
- Only one group found: no patient/slide structure from folders. Check filenames or use --group-depth.
- 100 annotation entries have no image of the same name.
- 7 annotated images contain zero objects: do NOT assume they are confirmed negatives.
- All images share one EXIF date: acquisition may be homogeneous (or EXIF stripped).
- No device EXIF: record the acquisition device from the dataset paper instead.