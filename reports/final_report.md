# PPG blood pressure tracking: incremental value of morphology beyond calibration, time and heart rate

Final report, 30 November 2026. See also the [short summary](research_summary.md), [validation status](validation_status.md) and the [supplementary audits](supplementary/).

 All BP errors are in mmHg. "Difference" means the MAE of the first model minus the MAE of the second, so negative values favour the first.

## 1. Abstract

This study asks whether PPG pulse morphology improves prediction of within-person blood pressure change beyond calibration BP, elapsed time and PPG heart rate, when calibration strictly precedes evaluation. It used PulseDB v2.0 with 900 training, 300 validation and 300 test participants from each of two sources (MIMIC-III and VitalDB). For the primary outcome, systolic BP change, adding morphology lowered participant-level MAE by 1.15 mmHg in MIMIC (95% CI 0.73 to 1.57) and 2.05 mmHg in VitalDB (1.57 to 2.51). Both mean gains exceed the prespecified 1 mmHg criterion, so the result is classed as practically supportive under the protocol's rules. The MIMIC result is fragile: it falls to 0.69 mmHg without the 5% of participants who gained most and to 0.84 mmHg with ridge regression. Remaining error is 11 to 12 mmHg. This is not clinical validation.

## 2. Introduction

A cuff reading can anchor a BP estimate, but BP then changes. A useful PPG signal has to tell us something about that change which the calibration value, the time since calibration and heart rate do not. This study isolates that increment. It does not claim to have invented BP tracking or calibration.

## 3. Related work

The search was focused, not systematic, and several entries were read as page summaries. Verify them before citing.

- PulseDB (Wang et al., 2023) provides the data and calibration-based and calibration-free testing.
- A PulseDB deep-learning benchmark reports calibrated and calibration-free SBP/DBP results.
- A code release by Godoi (unpublished manuscript) studies within-subject BP change from PPG morphology on PulseDB VitalDB. It is the closest overlap found.
- Other work covers delta calibration, calibration count and recalibration timing, PPG2BP-Net, anchored tracking on AuroraBP, and tracking during anaesthesia induction.

The contribution here is a benchmarking comparison: morphology over a calibration, time and heart-rate baseline, with chronological calibration, reported per source. Not finding this exact combination is not proof of novelty.

## 4. Research question and hypotheses

Does adding PPG morphology (M4) to calibration BP, time and heart rate (M2) reduce participant-level MAE of SBP change?

Practical support was defined before modelling and requires, in both sources: mean difference of −1 mmHg or better, a bootstrap 95% CI below zero, a mean still below zero after removing the 5% most favourable participants, more than half of participants improved, and passing QA checks. The 1 mmHg threshold is a project criterion, not a clinical one. The last two "concentration" conditions are this project's reading of "not driven by a small subset".

## 5. Dataset

PulseDB v2.0, 5,361 subject files (2,423 MIMIC-III derived, about 459 GB; 2,938 VitalDB derived, about 177 GB). Segments are 10 s at 125 Hz, with SBP and DBP from invasive arterial pressure. Files were listed by name and size for all subjects. Segment-level content was read for 3,696 subjects (1,920 MIMIC, 1,776 VitalDB), stopping once 1,500 eligible adults per source were reached.

## 6. Inclusion and exclusion criteria

- Adults aged 18 or older; missing age excluded.
- One case per participant: the longest eligible case, otherwise the next longest.
- Plausible labels: SBP 60 to 250, DBP 30 to 150, pulse pressure at least 10.
- Calibration: the earliest 3 plausible segments with usable PPG features.
- Evaluation: at least 5 minutes after calibration, at least 20 segments, at most 200 spread across the period.

| Outcome among processed subjects | MIMIC | VitalDB |
| --- | --- | --- |
| Eligible (any age) | 1,532 | 1,519 |
| No eligible case | 325 | 198 |
| Single segment only | 62 | 59 |
| Age missing | 1 | 0 |
| Total processed | 1,920 | 1,776 |

Segment exclusions: implausible BP, 14,409 (MIMIC) and 972 (VitalDB); PPG features unavailable, 1,263 (VitalDB). The per-segment exclusion log names participants and is not published; counts are in [results/tables/exclusions.csv](../results/tables/exclusions.csv).

## 7. Preprocessing

The released PPG_F signal was used. It is rescaled to 0 to 1 within each segment, so no absolute amplitude feature was used. Heart rate is 60 divided by the median interval between systolic peaks. Morphology features (rise and fall time, peak position, widths at 25, 50 and 75% height, areas, slopes, skew, kurtosis) are the median over at least 3 beats. Model inputs are the current value and its change from the calibration mean. Missingness was 0% for PPG heart rate and morphology and 0.6% for ECG heart rate.

Chronology: no processed case failed the checks for finite, strictly increasing, non-overlapping start times in sequence order. Times were not compared with the original source clocks.

BP labels: SBP is the mean of ABP at the released systolic peaks and DBP the mean at the released turning points. Recomputing 9,153 segments matched the labels to within 1e-13. This confirms the averaging rule, not the correctness of beat detection.

## 8. Experimental design

The participant split is 60/20/20 within source, seed 20261212. The 50 previously modelled subjects were barred from test (24 are in training or validation). Labels of 464 subjects had been viewed in an earlier variability audit, without modelling.

| Source | Split | Participants | Median calibration SBP | Median SD of SBP change | Median evaluation segments |
| --- | --- | --- | --- | --- | --- |
| MIMIC | train | 900 | 124.4 | 9.67 | 200 |
| MIMIC | validation | 300 | 124.2 | 9.68 | 200 |
| MIMIC | test | 300 | 130.2 | 9.68 | 200 |
| VitalDB | train | 900 | 114.9 | 12.61 | 200 |
| VitalDB | validation | 300 | 113.4 | 12.75 | 200 |
| VitalDB | test | 300 | 114.6 | 12.26 | 200 |

The MIMIC test group has a higher median calibration SBP than the MIMIC training group (130.2 against 124.4). The split was random and was not redrawn.

## 9. Models

M0 predicts no change. M1 uses calibration BP and time; M2 adds heart rate; M3 uses M1 plus morphology; M4 uses M2 plus morphology. Models were pooled over sources without a source feature, with participants weighted equally. Ridge and histogram gradient boosting were compared on validation data. Boosting with a quadratic time term was chosen and saved before test metrics (validation M4 MAE 11.59 for boosting, 12.96 for ridge).

## 10. Metrics

Mean absolute error of predicted BP change for each participant, then summarised across participants. Absolute BP error after calibration is identical by construction, because the prediction is calibration BP plus predicted change.

## 11. Statistical methods

Paired participant differences, 10,000 participant bootstrap resamples for 95% CIs, sign-flip tests with Holm correction across the two sources. Segments were not treated as independent.

## 12. Results

![MAE reduction with 95% confidence intervals](../figures/results/gain_with_ci.png)

### 12.1 Confirmatory: SBP change

| Model | MIMIC mean | MIMIC median | VitalDB mean | VitalDB median |
| --- | --- | --- | --- | --- |
| M0 zero change | 14.04 | 11.62 | 19.13 | 15.28 |
| M1 calibration BP + time | 12.96 | 11.46 | 14.50 | 13.19 |
| M2 + heart rate | 12.54 | 11.10 | 14.17 | 12.87 |
| M3 + morphology (no heart rate) | 11.46 | 10.01 | 12.18 | 10.67 |
| M4 + heart rate + morphology | 11.39 | 10.02 | 12.12 | 10.52 |

| Contrast | Source | Mean difference | Median difference | 95% CI | Improved | Mean without best 5% | Holm p |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M4 vs M2 (primary) | MIMIC | −1.15 | −0.84 | −1.57 to −0.73 | 62% | −0.69 | 0.0002 |
| M4 vs M2 (primary) | VitalDB | −2.05 | −1.90 | −2.51 to −1.57 | 72% | −1.53 | 0.0002 |

Verdict under the prespecified rules: **practically supportive**. In MIMIC the interval includes gains below 1 mmHg, so a gain of at least 1 mmHg is not established with 95% confidence there.

### 12.2 Secondary: supporting SBP contrasts

| Contrast | Source | Mean difference | Median difference | 95% CI | Improved | Mean without best 5% | Holm p |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M2 vs M1 | MIMIC | −0.42 | −0.28 | −0.69 to −0.14 | 60% | −0.12 | 0.0066 |
| M2 vs M1 | VitalDB | −0.33 | −0.20 | −0.55 to −0.10 | 57% | −0.06 | 0.0066 |
| M3 vs M1 | MIMIC | −1.50 | −1.47 | −2.00 to −1.00 | 68% | −0.95 | 0.0002 |
| M3 vs M1 | VitalDB | −2.31 | −2.13 | −2.83 to −1.78 | 71% | −1.73 | 0.0002 |
| M4 vs M1 | MIMIC | −1.57 | −1.43 | −2.08 to −1.06 | 70% | −1.00 | 0.0002 |
| M4 vs M1 | VitalDB | −2.38 | −2.14 | −2.91 to −1.83 | 72% | −1.80 | 0.0002 |
| M1 vs M0 | MIMIC | −1.08 | −0.31 | −2.00 to −0.16 | 54% | 0.07 | 0.0206 |
| M1 vs M0 | VitalDB | −4.63 | −1.55 | −5.85 to −3.53 | 74% | −2.97 | 0.0002 |
| M4 vs M0 | MIMIC | −2.64 | −1.57 | −3.49 to −1.79 | 67% | −1.65 | 0.0002 |
| M4 vs M0 | VitalDB | −7.01 | −3.98 | −8.39 to −5.74 | 83% | −5.20 | 0.0002 |

Heart rate alone adds little (0.3 to 0.4 mmHg). Morphology without heart rate (M3) performs almost as well as M4.

### 12.3 Secondary: DBP change

| Model | MIMIC mean | MIMIC median | VitalDB mean | VitalDB median |
| --- | --- | --- | --- | --- |
| M0 zero change | 6.97 | 5.57 | 10.40 | 8.00 |
| M1 calibration BP + time | 6.58 | 5.67 | 8.21 | 7.36 |
| M2 + heart rate | 6.37 | 5.38 | 7.86 | 6.95 |
| M3 + morphology (no heart rate) | 5.88 | 4.93 | 6.93 | 5.93 |
| M4 + heart rate + morphology | 5.87 | 4.80 | 6.96 | 5.98 |

| Contrast | Source | Mean difference | Median difference | 95% CI | Improved | Mean without best 5% | Holm p |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M4 vs M2 | MIMIC | −0.50 | −0.52 | −0.71 to −0.30 | 64% | −0.29 | 0.0002 |
| M4 vs M2 | VitalDB | −0.90 | −0.79 | −1.16 to −0.65 | 69% | −0.62 | 0.0002 |
| M2 vs M1 | MIMIC | −0.21 | −0.19 | −0.36 to −0.05 | 65% | −0.05 | 0.0089 |
| M2 vs M1 | VitalDB | −0.34 | −0.14 | −0.54 to −0.16 | 56% | −0.11 | 0.0012 |
| M1 vs M0 | MIMIC | −0.39 | −0.05 | −0.86 to 0.06 | 52% | 0.17 | 0.0978 |
| M1 vs M0 | VitalDB | −2.19 | −0.55 | −2.85 to −1.61 | 71% | −1.33 | 0.0002 |
| M4 vs M0 | MIMIC | −1.10 | −0.75 | −1.52 to −0.68 | 64% | −0.60 | 0.0002 |
| M4 vs M0 | VitalDB | −3.44 | −1.83 | −4.22 to −2.73 | 77% | −2.37 | 0.0002 |

Morphology improves DBP tracking by 0.50 and 0.90 mmHg. The 1 mmHg criterion was defined for SBP only.

### 12.4 Secondary: calibration budget

All budgets are scored on the same later window, after the 30th calibration segment, for the 286 participants per source who qualify.

| Calibration segments | Source | n | M0 | M1 | M2 | M4 | M4 − M2 | 95% CI |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | MIMIC | 286 | 14.81 | 13.47 | 13.01 | 12.14 | −0.87 | −1.33 to −0.43 |
| 1 | VitalDB | 286 | 20.12 | 14.40 | 14.03 | 12.44 | −1.59 | −2.14 to −1.04 |
| 3 | MIMIC | 286 | 14.38 | 13.21 | 12.75 | 11.74 | −1.01 | −1.45 to −0.59 |
| 3 | VitalDB | 286 | 19.50 | 14.45 | 14.19 | 12.33 | −1.86 | −2.36 to −1.36 |
| 5 | MIMIC | 286 | 14.15 | 13.04 | 12.62 | 11.84 | −0.78 | −1.24 to −0.32 |
| 5 | VitalDB | 286 | 19.02 | 14.55 | 14.32 | 12.50 | −1.82 | −2.35 to −1.27 |
| 10 | MIMIC | 286 | 13.83 | 13.05 | 12.70 | 11.49 | −1.22 | −1.65 to −0.79 |
| 10 | VitalDB | 286 | 18.20 | 14.42 | 14.20 | 12.25 | −1.95 | −2.46 to −1.44 |
| 30 | MIMIC | 286 | 13.16 | 12.55 | 12.31 | 11.15 | −1.16 | −1.57 to −0.76 |
| 30 | VitalDB | 286 | 16.56 | 14.06 | 13.84 | 11.70 | −2.14 | −2.68 to −1.63 |

The MIMIC gain is below 1 mmHg with 1 and 5 calibration segments.

### 12.5 Secondary: large SBP changes (10 mmHg or more)

| Source | Participants with such changes | Segments | No change MAE | M2 MAE | M4 MAE | M2 direction correct | M4 direction correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MIMIC | 294 of 300 | 28,307 | 20.24 | 15.22 | 13.83 | 69.7% | 77.9% |
| VitalDB | 300 of 300 | 34,706 | 24.34 | 17.48 | 13.77 | 75.9% | 84.6% |

### 12.6 Secondary, descriptive: variability terciles

Terciles are computed from test labels and were not used for any choice.

| Source | Variability tercile | M0 | M1 | M2 | M4 | M4 − M2 95% CI |
| --- | --- | --- | --- | --- | --- | --- |
| MIMIC | low | 8.45 | 10.75 | 9.74 | 8.20 | −2.27 to −0.83 |
| MIMIC | middle | 13.03 | 11.41 | 11.16 | 10.31 | −1.44 to −0.27 |
| MIMIC | high | 20.63 | 16.71 | 16.71 | 15.67 | −1.85 to −0.22 |
| VitalDB | low | 12.85 | 10.95 | 10.91 | 9.69 | −2.10 to −0.32 |
| VitalDB | middle | 19.64 | 13.69 | 13.15 | 10.95 | −2.93 to −1.46 |
| VitalDB | high | 24.89 | 18.84 | 18.44 | 15.72 | −3.55 to −1.91 |

### 12.7 Secondary: cross-source

| Direction | M0 | M1 | M2 | M4 | M4 − M2 (95% CI) |
| --- | --- | --- | --- | --- | --- |
| Train MIMIC, test VitalDB | 19.13 | 16.65 | 16.15 | 13.70 | −2.45 (−3.01 to −1.90) |
| Train VitalDB, test MIMIC | 14.04 | 15.34 | 14.70 | 13.16 | −1.54 (−2.11 to −0.99) |

### 12.8 Null and negative findings

- In MIMIC, calibration plus time (M1) did not improve DBP over predicting no change (CI −0.86 to 0.06).
- Among low-variability MIMIC participants, M1 and M2 were worse than predicting no change, and M4 was only slightly better (8.20 against 8.45).
- A model trained on VitalDB with heart rate (M2) was worse on MIMIC than predicting no change (14.70 against 14.04).

### 12.9 Exploratory: feature importance

In permutation importance, calibration SBP dominates (MAE rises 6.15 when permuted), followed by change in pulse kurtosis (0.98), change in upslope (0.46) and upslope (0.43). Features are correlated, so these values are not independent effects or physiological explanations. No CNN was run.

## 13. Robustness

SBP change, M4 minus M2.

![Sensitivity analyses](../figures/robustness/sensitivity_analyses.png)

| Analysis | MIMIC difference (95% CI) | MIMIC n | MIMIC without best 5% | VitalDB difference (95% CI) | VitalDB n | VitalDB without best 5% |
| --- | --- | --- | --- | --- | --- | --- |
| Primary | −1.15 (−1.57 to −0.73) | 300 | −0.69 | −2.05 (−2.51 to −1.57) | 300 | −1.53 |
| Other model family (ridge) | −0.84 (−1.16 to −0.52) | 300 | −0.50 | −1.16 (−1.57 to −0.74) | 300 | −0.74 |
| Gap 0 min | −1.12 (−1.53 to −0.71) | 300 | −0.68 | −2.06 (−2.51 to −1.60) | 300 | −1.55 |
| Gap 10 min | −1.13 (−1.56 to −0.72) | 295 | −0.67 | −2.00 (−2.52 to −1.49) | 292 | −1.43 |
| Stricter BP limits | −1.07 (−1.47 to −0.66) | 293 | −0.64 | −2.08 (−2.55 to −1.61) | 294 | −1.57 |
| ECG heart rate | −1.18 (−1.62 to −0.75) | 300 | −0.70 | −2.07 (−2.55 to −1.58) | 300 | −1.52 |
| Raw PPG morphology | −1.38 (−1.85 to −0.93) | 300 | −0.89 | −1.72 (−2.23 to −1.20) | 300 | −1.20 |
| Timing features only | −0.62 (−1.00 to −0.23) | 300 | −0.20 | −1.37 (−1.79 to −0.93) | 300 | −0.93 |
| Shape features only | −1.05 (−1.46 to −0.65) | 300 | −0.60 | −1.75 (−2.21 to −1.28) | 300 | −1.24 |
| All ages | −1.17 (−1.59 to −0.75) | 300 | −0.72 | −1.98 (−2.44 to −1.50) | 303 | −1.43 |

The VitalDB mean difference stays at or beyond 1 mmHg in every row. MIMIC falls below 1 mmHg with ridge regression and with timing features only, and no MIMIC row stays at 1 mmHg after removing the best 5%.

### Participant bootstrap stability

SBP change, M4 minus M2. Intervals were recomputed with 50 bootstrap seeds, and the share of resamples was taken over 100,000 resamples.

| Source | CI lower bound across seeds | CI upper bound across seeds | Resamples with any gain | Resamples with a gain of at least 1 mmHg |
| --- | --- | --- | --- | --- |
| MIMIC | −1.57 to −1.55 | −0.74 to −0.72 | 100% | 76% |
| VitalDB | −2.54 to −2.51 | −1.58 to −1.56 | 100% | 100% |

Intervals with 1,000, 5,000 and 50,000 resamples were close to these.

### Leakage and QA checks

| Check | Result | Note |
| --- | --- | --- |
| Subject-disjoint split | PASS |  |
| Calibration and evaluation from one case | PASS | held by construction and unit test |
| Calibration precedes evaluation | PASS | minimum start-to-start 310 s |
| Calibration and evaluation indices disjoint | PASS |  |
| Prior 50 absent from test | PASS |  |
| Calibration baseline recomputes | PASS |  |
| Delta target uses only current label and calibration | PASS |  |
| No participant ID, case ID or source among features | PASS |  |
| Preprocessing fitted on training rows only | PASS |  |
| Selection frozen on validation before test metrics | PASS |  |
| Eligibility independent of model outcomes | PASS |  |
| Predictions unchanged with test labels and IDs hidden | PASS |  |
| Same seed reproduces predictions | PASS |  |
| Stored primary MAE reproduces | PASS |  |
| Zero-change predictor matches direct calculation | PASS |  |
| Randomized-label sanity test | PASS | shuffled 16.61, constant 16.58, zero change 16.58 |
| Released labels reproduced from ABP at released peak indices | PASS | 9,153 segments; max difference 8.5e-14 mmHg |

### Deviations from the plan, and work not done

- Looser BP plausibility limits were not tested (stricter limits were).
- Segment counts, age and missingness were not collected for the 1,665 unprocessed subjects.
- BP labels were not re-derived with independent beat detection, and beat boundaries and invalid beats were not audited.
- Secondary analyses reused the primary hyperparameters (decided before modelling, for compute).
- No repeated calibration sampling: calibration always uses the earliest segments.
- The optional CNN has not yet been run.
- A further pass over the raw files stopped on the Google Drive download quota. The inventory of unprocessed subjects, independent beat detection, looser limits and the exploratory CNN are pending.
- Items that are still open are tracked in [validation_status.md](validation_status.md).

## 14. Limitations

- Labels come from invasive ABP. This is not clinical validation and not an earlobe-cuff study.
- PulseDB's signal selection, including PPG to ABP correlation, favours clean and related signals. The gain may be smaller on unselected PPG.
- MIMIC (intensive care) and VitalDB (surgery) differ. Early VitalDB calibration may coincide with anaesthesia induction; this was not checked.
- Per-segment rescaling removes PPG amplitude.
- Elapsed time is within one case. Nothing here speaks to recalibration over days.
- Morphology and heart rate share timing information.
- The study measures incremental model value, not device performance.

## 15. Discussion

Morphology carried information about BP change that calibration, time and heart rate did not, in both sources and in every sensitivity analysis run. The size differs: about 2 mmHg in VitalDB and about 1 mmHg in MIMIC, where the estimate depends on model family and on the participants who gain most. This study cannot say why the sources differ. Errors of 11 to 12 mmHg remain, and for low-variability MIMIC participants predicting no change is nearly as good.

## 16. Conclusion

Under the prespecified rules, PPG morphology adds practically meaningful value for tracking SBP change in this benchmark. The evidence is solid for direction in both sources and for size in VitalDB, and marginal for size in MIMIC. It does not show that PPG is accurate enough to measure blood pressure.

## 17. Reproducibility

Code, configs and aggregate results are in this repository. Raw data, split lists and participant-level outputs are kept outside it; see [reproducibility](../docs/reproducibility.md).

    pip install -r requirements.txt
    python -m pytest -q tests
    python -m src.data.cohort . RAW
    python -m src.calibration.splits . RAW
    python -m src.evaluation.analysis .
    python -m src.evaluation.audit .
    python -m src.evaluation.report .

splits/prior_exposure_ids.csv must list the 50 excluded subjects. Run on a free Colab CPU runtime (2 cores). Analysis took about 45 minutes; extraction took several hours, limited by Drive reading speed. The 9 unit tests passed again after the full run.

## 18. References

1. Wang et al. PulseDB, Frontiers in Digital Health, 2023. https://pmc.ncbi.nlm.nih.gov/articles/PMC9944565/
2. PulseDB deep-learning benchmark. https://arxiv.org/html/2502.19167
3. Godoi, code release. https://github.com/LeGodoi-engbio/ppg-bp-estimation
4. Delta calibration, Diagnostics, 2026. https://www.mdpi.com/2075-4418/16/22/3713
5. PPG2BP-Net. https://www.nature.com/articles/s41598-023-35492-y
6. Change-point recalibration. https://arxiv.org/pdf/2608.18639
7. AuroraBP anchored tracking. https://arxiv.org/pdf/2610.29091
8. VitalDB calibration study. https://arxiv.org/pdf/2404.16049
9. Anaesthesia induction tracking. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9897516/

Data licences: MIMIC-III derived files ODbL 1.0; VitalDB derived files CC BY-NC-SA 4.0 (non-commercial).
