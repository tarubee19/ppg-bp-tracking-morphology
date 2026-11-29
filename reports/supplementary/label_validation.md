# BP label validation

Formula: SBP = mean of ABP_Raw at ABP_SPeaks; DBP = mean of ABP_Raw at ABP_Turns (1-based indices).

Sample: up to 3 evaluation segments per eligible subject, 9153 segments. Maximum absolute difference SBP 8.5e-14 mmHg, DBP 4.3e-14 mmHg. Segments differing by more than 0.01 mmHg: 0.

This verifies the released aggregation, not beat-detection correctness. Implausible segments are listed in the exclusion log.
