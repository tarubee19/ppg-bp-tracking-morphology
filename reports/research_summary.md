# Research summary

**Question.** After calibration, does PPG pulse morphology improve tracking of blood pressure change beyond calibration BP, elapsed time and heart rate?

**Design.** PulseDB v2.0; 900 training, 300 validation and 300 test participants from each of MIMIC-III and VitalDB derived data; calibration strictly before evaluation; protocol frozen before modelling.

**Result.** Adding morphology lowered participant-level MAE of SBP change from 12.54 to 11.39 mmHg in MIMIC (reduction 1.15, 95% CI 0.73 to 1.57; 62% of participants improved) and from 14.17 to 12.12 mmHg in VitalDB (2.05, 1.57 to 2.51; 72%). For DBP the reductions were 0.50 and 0.90 mmHg.

**Reading.** Practically supportive under the prespecified rule. Evidence for the size of the effect is solid in VitalDB and marginal in MIMIC (0.84 mmHg with ridge regression; 0.69 mmHg without the 5% who gained most).

**What it does not show.** That PPG measures blood pressure accurately enough for use: errors remain 11 to 12 mmHg, labels are invasive, and there is no clinical validation.

Next: [technical report](final_report.md) · [validation status](validation_status.md)
