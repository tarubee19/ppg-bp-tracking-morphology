# Methodology

Pipeline diagram: [diagrams/research_pipeline.md](diagrams/research_pipeline.md). Module-level notes: [pipeline_specification.md](pipeline_specification.md).

## Cohort

- Adults (18+), processed in a seeded random order (seed 20261212) until 1,500 eligible per source.
- One recording case per participant: the longest eligible case, otherwise the next longest.
- Plausible labels: SBP 60 to 250, DBP 30 to 150, pulse pressure at least 10 mmHg.

## Calibration and evaluation

- Calibration: the earliest 3 plausible segments with usable PPG features.
- Evaluation: starts at least 5 minutes after the last calibration segment; at least 20 segments, at most 200 spread across the period.
- Timeline: [diagrams/calibration_timeline.md](diagrams/calibration_timeline.md).

## Signals and features

- Released `PPG_F` segments, 10 s at 125 Hz, rescaled 0 to 1 per segment, so no amplitude features.
- Heart rate: 60 divided by the median interval between PPG systolic peaks.
- 14 morphology features, median over at least 3 beats: rise and fall time, peak position, widths at 25/50/75% height, width fraction, systolic and diastolic area and their ratio, up and down slope, skew, kurtosis.
- Model inputs are the current value and its change from the calibration mean.

## Labels and target

SBP is the mean invasive arterial pressure at the released systolic peaks, DBP at the released turning points. The target is the value minus the calibration mean.

## Models

M0 predicts no change; M1 uses calibration SBP and DBP and time; M2 adds heart rate; M3 is M1 plus morphology; M4 is M2 plus morphology ([diagram](diagrams/model_comparison.md)). Ridge and histogram gradient boosting were compared on validation participants. Sources are pooled with no source feature, and every participant carries equal training weight.
