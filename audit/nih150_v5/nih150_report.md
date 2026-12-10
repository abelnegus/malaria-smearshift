# Audit report: nih150
Root: `C:\datasets\NIH NLM thick blood smear 150`

- **name**: nih150
- **root**: C:\datasets\NIH NLM thick blood smear 150
- **n_images**: 1883
- **n_image_files_unreadable**: 0
- **n_annotation_files_seen**: 1830
- **n_annotation_files_unparsed**: 0
- **annotation_stem_collisions**: 0
- **extensions**: {'.jpg': 1883}
- **dimensions_top**: [('4032x3024', 1883)]
- **orientation_tags**: {6: 1883}
- **devices_top**: [('samsung SM-G930F', 1883)]
- **distinct_dates**: 29
- **date_range**: ['2017-06-07', '2017-10-23']
- **n_groups**: 150
- **images_per_group**: {'min': 4, 'median': 12.0, 'max': 22}
- **largest_groups**: [('TF102_234', 22), ('TF15_C87P48', 21), ('TF45_UW18', 21), ('TF86_BD2_93', 21), ('TF31_Sc440', 20)]
- **images_with_annotation**: 1830
- **images_without_annotation**: 53
- **annotation_stems_without_image**: 0
- **nih_count_check**: {'ok': 1810, 'header_count_differs': 20}
- **images_with_objects_outside_raw_image**: 0
- **object_shapes_by_class**: {'parasite:circle': 84509, 'wbc:point': 35449}
- **annotation_formats**: {'nih_txt': 1830}
- **objects_by_class**: {'parasite': 84509, 'wbc': 35449}
- **median_box_size_px_by_class**: {'parasite': 42.2}
- **annotated_images_with_zero_objects**: 0
- **objects_per_image**: {'median': 44.0, 'p10': 20, 'p90': 150}
- **median_object_size_px**: {'median': 42.2, 'p10': 34.3, 'p90': 52.1}
- **nih_dim_check**: {'matches_transposed': 1830}
- **nih_unparsed_object_lines**: 0
- **near_duplicates**: {'pairs_total': 11, 'same_group': 11, 'across_groups': 0, 'examples_across_groups': [], 'clusters': {'n_clusters': 1872, 'n_multi_image_clusters': 11, 'images_in_multi_image_clusters': 22, 'largest_cluster': 2}}

## Flags
- 53 images have no matched annotation file. For NIH/NLM this is by design (annotation stops once 200 WBCs are counted): they are NOT confirmed negatives and must be excluded from false-positive evaluation. For other datasets: negatives, or unmatched names?
- EXIF orientation tags other than 1 present: {6: 1883}. NIH/NLM README: read images IGNORING the flag (Pillow does by default; OpenCV rotates unless cv2.IMREAD_IGNORE_ORIENTATION). Other datasets: decide by overlay.
- 20 NIH files: header object count differs from the number of lines.