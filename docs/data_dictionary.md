# Data dictionary

No participant-level data is in this repository.

## PulseDB fields read by the code

`Subj_Wins`: `T` (sample times), `SegSBP`, `SegDBP`, `CaseID`, `WinSeqID`, `Age`, `PPG_F`, `PPG_Raw`, `PPG_SPeaks`, `PPG_Turns`, `ECG_RPeaks`, `ABP_Raw`, `ABP_SPeaks`, `ABP_Turns`.

## Model table columns

| Column | Meaning |
| --- | --- |
| `base_sbp`, `base_dbp` | mean of the calibration labels (mmHg) |
| `t`, `t2`, `logt` | minutes since the last calibration segment, and transforms |
| `hr`, `ecg_hr` | heart rate from PPG or ECG (beats per minute) |
| `rise_s` ... `kurt` | morphology features, see [methodology](methodology.md) |
| `d_<name>` | current value minus calibration mean |
| `d_sbp`, `d_dbp` | targets: change from calibration (mmHg) |

## Published result files

| File | Content |
| --- | --- |
| `results/tables/results.json` | all primary and secondary aggregate results |
| `results/tables/extras.json` | bootstrap stability |
| `results/tables/table_*.csv` | the report tables |
| `results/tables/split_counts.csv`, `eligibility.csv`, `exclusions.csv` | cohort counts |
| `results/tables/feature_*.csv` | feature importance, correlation, missingness |
| `results/metrics/gain_histogram.csv` | binned per-participant gains (counts only, no identifiers) |
