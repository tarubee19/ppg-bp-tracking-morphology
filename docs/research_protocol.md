# Research protocol (frozen before any model was fitted on this cohort, 24 November 2026)

Incremental-value and benchmarking study. No claim of novelty for BP tracking or calibration.

Primary question: does PPG morphology improve within-person SBP-change prediction beyond calibration BP, elapsed time and PPG heart rate?

- Cohort: adults (age 18+); seeded order (20261212); first 1,500 eligible per source. Longest case, else next longest; never across cases.
- Calibration: earliest 3 plausible segments with usable PPG features. Evaluation starts 5 minutes after the last; 20+ segments; at most 200, evenly spread.
- Plausibility: SBP 60-250, DBP 30-150, pulse pressure 10+ mmHg.
- Split 60/20/20 by participant within source. The 50 previously modelled subjects are barred from test.
- Primary comparison: M4 (calibration BP, time, HR, morphology) minus M2 (calibration BP, time, HR), participant MAE of delta SBP, per source.
  HR inputs are current HR and its change from calibration HR; morphology inputs are built the same way.
- Models pooled over sources, no source feature. Training rows weighted so each participant counts equally.
- Time representation chosen by M1 ridge on validation. Algorithm family (ridge or boosting) chosen by lowest validation M2+M4 MAE. Saved before test metrics.
- Practical support: in BOTH sources mean difference <= -1 mmHg, bootstrap 95% CI (10,000 participant resamples) below 0, mean still below 0 after removing the 5% most favourable participants, and more than half of participants improved.
- Sign-flip p-values with Holm correction across the two sources.
- Secondary: DBP, calibration budget (1,3,5,10,30; common window after the 30th segment), gaps 0/10 min, stricter BP limits, ECG HR, raw PPG morphology, morphology subsets, all ages, 10 mmHg large changes, variability terciles, cross-source.
- CNN: not run unless added later as exploratory.
- Absolute post-calibration error equals delta error by construction (absolute = baseline + predicted delta).

Known exposure: labels of 464 subjects were viewed in the Phase 0 variability audit (no models); the 50 earlier subjects were modelled.

Amendment 24 November 2026, before any model was fitted: secondary analyses that use the primary algorithm family reuse the hyperparameters chosen for the primary analysis (compute limit).
