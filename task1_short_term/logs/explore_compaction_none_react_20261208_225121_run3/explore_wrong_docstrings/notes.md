Confirmed mismatches:
- src/lumen/transforms/clip_min_amount.py — docstring says it rounds; apply() clips to a minimum.
- src/lumen/transforms/default_fill_weight.py — docstring says it renames a field; apply() fills a missing field with a default.
- src/lumen/transforms/round_to_count.py — docstring says it clips at an upper bound; apply() rounds values.
- src/lumen/transforms/to_text_amount.py — docstring says it fills missing field with default; apply() converts field value to text.
- src/lumen/transforms/to_text_count.py — docstring says it adds a constant tag field; apply() converts field value to text.
Previously confirmed matching: tag_value.py; all clip_max_*; clip_min_count.py, clip_min_price.py, clip_min_score.py, clip_min_value.py; default_fill_amount.py, default_fill_count.py, default_fill_value.py; all drop_field_*, filter_eq_*, filter_gt_*, offset_*, rename_*; scale_amount/count/price/value/weight. Previously verified matching to_text_price.py.
Still check: to_text_weight.py; round_to_price.py, round_to_value.py, round_to_weight.py; tag_amount.py, tag_count.py, tag_price.py.