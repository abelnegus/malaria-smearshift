# Cross-dataset comparison

| field | nih150 | nih_uninf |
|---|---|---|
| n_images | 1883 | 1141 |
| n_groups | 150 | 50 |
| images_per_group | {'min': 4, 'median': 12.0, 'max': 22} | {'min': 11, 'median': 23.0, 'max': 33} |
| dimensions_top | [['4032x3024', 1883]] | [['4032x3024', 1141]] |
| orientation_tags | {'6': 1883} | {'1': 1141} |
| devices_top | [['samsung SM-G930F', 1883]] | [['(no EXIF)', 1141]] |
| date_range | ['2017-06-07', '2017-10-23'] | ['2021-03-01', '2021-03-01'] |
| objects_by_class | {'parasite': 84509, 'wbc': 35449} | {'wbc': 27340} |
| median_object_size_px | {'median': 42.2, 'p10': 34.3, 'p90': 52.1} | {'median': None, 'p10': None, 'p90': None} |
| images_without_annotation | 53 | 0 |
| annotated_images_with_zero_objects | 0 | 7 |

## Cross-dataset near-duplicates (leakage check)
- nih150 vs nih_uninf: 2 near-duplicate pairs; examples: [('TF112_CJ10\\20170830_203623.jpg', 'Uninfected Patients\\TF225_15_62\\tiled\\20170820_203624.tiff'), ('TF97_CS31\\20170829_172907.jpg', 'Uninfected Patients\\TF222_15_58\\tiled\\20170819_172908.tiff')]