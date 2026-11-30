# Pipeline specification

1. src.data.cohort: seeded shuffle per source; shards of 48 subjects; stops at 1,500 eligible adults per source; resumable.
2. src.data.extract: per case time checks; plausibility filter; longest case with fallback; 3 calibration segments (up to 30 kept for the budget analysis); up to 200 evaluation segments for gaps of 0, 5 and 10 minutes.
3. src.calibration.splits: frozen 60/20/20 participant split; earlier 50 barred from test; gate of 300 test participants per source.
4. src.evaluation.analysis: selection on validation, then primary and secondary analyses.
5. src.evaluation.audit and src.evaluation.report: leakage checks, tables, figures, audit documents.

## Features (amplitude free)
Heart rate = 60 / median interval between PPG systolic peaks. Per beat (foot to foot, 0.3-2.0 s, one peak), after removing the foot-to-foot line and scaling to unit peak: rise_s, fall_s, peak_pos (rise/duration), w25_s, w50_s, w75_s (time above 25/50/75% height), w50_frac, sys_area, dia_area, area_ratio, up_slope, down_slope, skew, kurt. Segment value = median over beats (3+ beats). Model inputs are the current value and its change from the calibration mean.

## Labels
SBP = mean ABP at systolic peaks; DBP = mean ABP at turning points. Target = value minus mean of the calibration values.
