# Research question and hypotheses

Source of truth: the [frozen protocol](research_protocol.md), written before any model was fitted on this cohort.

**Primary question.** Does PPG morphology improve within-person SBP-change prediction beyond calibration BP, elapsed time and PPG heart rate?

| Type | Content |
| --- | --- |
| Primary endpoint | Participant-level MAE of SBP change, M4 minus M2, per source |
| Primary support rule | In both sources: mean difference of -1 mmHg or better; bootstrap 95% CI below 0; mean below 0 without the 5% most favourable participants; more than half improved; QA passed |
| Secondary | DBP; calibration budget 1, 3, 5, 10, 30; gaps 0 and 10 minutes; stricter BP limits; ECG heart rate; raw-PPG morphology; timing-only and shape-only features; all ages; changes of 10 mmHg or more; variability terciles; cross-source |
| Exploratory | Permutation importance (run); compact CNN (not run) |

The 1 mmHg threshold is a project criterion. The two concentration conditions are this project's reading of "not driven by a small subset".

Outcome under the rule: **practically supportive**, with a marginal MIMIC result.
