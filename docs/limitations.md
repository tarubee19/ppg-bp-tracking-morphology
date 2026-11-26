# Limitations

## Data

- Labels come from invasive arterial pressure. This is not clinical validation and not an earlobe-cuff study.
- PulseDB kept segments by signal-quality rules, including PPG to ABP correlation, which favours clean and related signals.
- MIMIC (intensive care) and VitalDB (surgery) differ. Early VitalDB calibration may coincide with anaesthesia induction (not checked).
- PPG is rescaled 0 to 1 per segment, so amplitude is unavailable.
- Time order was checked from stored segment times only, not against the original source clocks.

## Design

- Elapsed time is within one case; nothing here speaks to recalibration over days.
- Calibration always uses the earliest segments; no repeated calibration sampling.
- Secondary analyses reuse the primary hyperparameters.
- Heart rate and beat timing are related, so morphology and HR features share information.
- Variability terciles use test labels and are descriptive only.
- Labels of 464 subjects were viewed earlier, and 50 subjects were modelled earlier (barred from test).

## Results

- The MIMIC reduction falls below 1 mmHg with ridge regression, with timing features only, and after removing the 5% of participants who gained most.
- Remaining SBP-change error is 11 to 12 mmHg.
- 28 to 38% of participants were worse with morphology.
- The study measures incremental model value, not device performance.
