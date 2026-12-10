# Audit report: ghana
Root: `C:\datasets\Ghana\Thick`

- **name**: ghana
- **root**: C:\datasets\Ghana\Thick
- **n_images**: 3045
- **n_image_files_unreadable**: 0
- **n_annotation_files_seen**: 3045
- **n_annotation_files_unparsed**: 0
- **annotation_stem_collisions**: 0
- **extensions**: {'.jpg': 3045}
- **dimensions_top**: [('4096x3072', 2656), ('2976x2976', 271), ('1600x1200', 7), ('1803x1820', 1), ('1880x1697', 1)]
- **orientation_tags**: {1: 600, 6: 2434, 3: 11}
- **devices_top**: [('samsung SM-A022F', 2726), ('LG Electronics LG-H815', 319)]
- **distinct_dates**: 11
- **date_range**: ['2015-01-01', '2023-02-23']
- **n_groups**: 1
- **images_per_group**: {'min': 3045, 'median': 3045, 'max': 3045}
- **largest_groups**: [('images', 3045)]
- **images_with_annotation**: 3045
- **images_without_annotation**: 0
- **annotation_stems_without_image**: 0
- **nih_count_check**: {}
- **images_with_objects_outside_raw_image**: 0
- **object_shapes_by_class**: {'parasite:box': 360884, 'wbc:box': 16174}
- **annotation_formats**: {'yolo': 3045}
- **objects_by_class**: {'parasite': 360884, 'wbc': 16174}
- **median_box_size_px_by_class**: {'parasite': 51.4, 'wbc': 143.6}
- **annotated_images_with_zero_objects**: 2
- **objects_per_image**: {'median': 94, 'p10': 39, 'p90': 244}
- **median_object_size_px**: {'median': 52.0, 'p10': 44.2, 'p90': 64.8}
- **nih_dim_check**: {}
- **nih_unparsed_object_lines**: 0
- **near_duplicates**: {'pairs_total': 260, 'same_group': 260, 'across_groups': 0, 'examples_across_groups': [], 'clusters': {'n_clusters': 2844, 'n_multi_image_clusters': 120, 'images_in_multi_image_clusters': 321, 'largest_cluster': 12}}
- **degenerate_boxes_dropped**: {'wbc': 92, 'parasite': 16}

## Flags
- Only one group found: no patient/slide structure from folders. Check filenames or use --group-depth.
- 2 annotated images contain zero objects: do NOT assume they are confirmed negatives.
- EXIF orientation tags other than 1 present: {1: 600, 6: 2434, 3: 11}. NIH/NLM README: read images IGNORING the flag (Pillow does by default; OpenCV rotates unless cv2.IMREAD_IGNORE_ORIENTATION). Other datasets: decide by overlay.
- 108 zero-width/height boxes were dropped: {'wbc': 92, 'parasite': 16}.