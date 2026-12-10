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
- **n_groups**: 50
- **images_per_group**: {'min': 11, 'median': 23.0, 'max': 33}
- **largest_groups**: [('TF205_HT16', 33), ('TF227_15_64', 33), ('TF236_15_75', 33), ('TF241_15_80', 33), ('TF211_15_41', 31)]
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
- **near_duplicates**: {'pairs_total': 2, 'same_group': 2, 'across_groups': 0, 'examples_across_groups': []}

## Flags
- 100 annotation entries have no image of the same name.
- 7 annotated images contain zero objects: do NOT assume they are confirmed negatives.
- All images share one EXIF date: acquisition may be homogeneous (or EXIF stripped).
- No device EXIF: record the acquisition device from the dataset paper instead.