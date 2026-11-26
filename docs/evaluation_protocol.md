# Evaluation protocol

- **Split:** 60/20/20 by participant within source. 50 previously modelled subjects are barred from test (24 of them are in training or validation).
- **Selection:** time representation and algorithm family are chosen on validation participants and saved to `configs/selection_frozen.json` before test metrics.
- **Metric:** MAE of predicted BP change for each participant, then summarised across participants.
- **Uncertainty:** 10,000 participant bootstrap resamples of paired differences.
- **Testing:** sign-flip test on paired differences, Holm correction across the two sources.
- **Leakage audit:** [reports/supplementary/leakage_audit.md](../reports/supplementary/leakage_audit.md).

## Sign convention

Result files store `M4 minus M2`, so negative values favour morphology. Figures show the same quantity as an MAE reduction, so positive values favour morphology.

Absolute BP error after calibration equals the change error by construction, because the prediction is calibration BP plus predicted change.

## Known prior exposure

Labels of 464 subjects were viewed in an earlier variability audit (no modelling), and 50 subjects were modelled earlier.
