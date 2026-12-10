The bug where refunds are booked with the wrong amount was fixed by modifying the way amounts are handled in the money helper functions. Specifically:
- Updated the money helper to correctly account for negative amounts in `to_cents` function.
- Adjusted minimum and maximum amount clipping in respective transform classes. 

Project checks now pass, but there is a linting warning about long lines.