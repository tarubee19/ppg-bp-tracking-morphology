# Data audit

| source | outcome | participants |
| --- | --- | --- |
| MIMIC | age_missing | 1 |
| MIMIC | eligible | 1532 |
| MIMIC | no_eligible_case | 325 |
| MIMIC | single_segment | 62 |
| Vital | eligible | 1519 |
| Vital | no_eligible_case | 198 |
| Vital | single_segment | 59 |

## Exclusions

| source | reason | count |
| --- | --- | --- |
| MIMIC | implausible_bp | 14409 |
| Vital | implausible_bp | 972 |
| Vital | ppg_features_unavailable | 1263 |

## Cohort medians

| source | split | base_sbp | base_dbp | sd_dsbp | sd_ddbp | n_eval |
| --- | --- | --- | --- | --- | --- | --- |
| MIMIC | test | 130.188 | 61.417 | 9.685 | 4.746 | 200.000 |
| MIMIC | train | 124.362 | 61.706 | 9.675 | 4.993 | 200.000 |
| MIMIC | validation | 124.233 | 62.863 | 9.678 | 4.816 | 200.000 |
| Vital | test | 114.564 | 62.595 | 12.257 | 6.683 | 200.000 |
| Vital | train | 114.888 | 63.150 | 12.611 | 6.915 | 200.000 |
| Vital | validation | 113.375 | 61.639 | 12.746 | 7.048 | 200.000 |

PPG_F and PPG_Raw are rescaled to 0-1 within every segment in the audited files, so absolute amplitude features were not used.
