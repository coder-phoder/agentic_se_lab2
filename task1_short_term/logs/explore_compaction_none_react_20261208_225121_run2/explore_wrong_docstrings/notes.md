Confirmed mismatch paths:
- src/lumen/transforms/clip_min_amount.py — docstring says rounds numeric field; apply clips field to a minimum.
- src/lumen/transforms/default_fill_weight.py — docstring says renames field; apply fills missing field with default.
- src/lumen/transforms/round_to_count.py — docstring says clips at upper bound; apply rounds field to digits.
- src/lumen/transforms/to_text_amount.py — docstring says fills a missing field with default; apply converts field to text.
- src/lumen/transforms/to_text_count.py — docstring says adds constant tag field; apply converts field to text.
All other transform modules checked and found no mismatch.