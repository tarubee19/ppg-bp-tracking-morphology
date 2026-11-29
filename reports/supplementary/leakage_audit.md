# Leakage and QA audit

| Check | Result | Note |
| --- | --- | --- |
| Subject-disjoint splits | PASS |  |
| Prior 50 absent from test | PASS |  |
| Calibration and evaluation indices disjoint | PASS |  |
| Calibration precedes evaluation by 5 minutes | PASS | minimum start-to-start 310.0 s |
| One case per participant | PASS | extraction takes calibration and evaluation from a single case (unit tested) |
| Calibration baseline recomputes | PASS |  |
| Delta target uses only current label and calibration | PASS |  |
| No ID, source or label among features | PASS |  |
| Preprocessing fitted on training rows only | PASS |  |
| Predictions unchanged when test labels and IDs are hidden | PASS |  |
| Refit with same seed reproduces predictions | PASS |  |
| Stored primary MAE reproduces | PASS | pooled test MAE 11.757 |
| Zero-change predictor equals direct calculation | PASS |  |
| Randomized-label sanity test | PASS | shuffled 16.610, constant 16.579, zero-change 16.580 |
| Selection frozen on validation before test metrics | PASS | configs/selection_frozen.json; code path |
| Eligibility independent of model outcomes | PASS | splits.py reads eligibility and age only |
| Released labels re-derived from ABP | PASS | n=9153 segments, max difference 8.5e-14 mmHg |
