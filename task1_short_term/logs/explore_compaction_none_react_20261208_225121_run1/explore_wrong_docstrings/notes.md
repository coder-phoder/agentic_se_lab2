Confirmed mismatches so far:
- src/lumen/transforms/clip_min_amount.py — docstring says rounds a numeric field; apply() clips to a minimum.
- src/lumen/transforms/default_fill_weight.py — docstring says renames a field; apply() fills a missing field with a default.
- src/lumen/transforms/round_to_count.py — docstring says clips at an upper bound; apply() rounds to self.digits.
Remaining to inspect: round_to_weight.py; all five scale_* files; all four tag_* files; all four to_text_* files.