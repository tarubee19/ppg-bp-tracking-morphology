# Validation and robustness

```mermaid
flowchart TD
    P[Primary result: M4 vs M2 on test participants]
    P --> Q[Integrity]
    Q --> Q1[17 leakage and QA checks: passed]
    Q --> Q2[Unit tests on synthetic data: 9 passed]
    Q --> Q3[Released labels re-derived from ABP at released peaks]
    P --> S[Sensitivity]
    S --> S1[Model family, BP limits, heart-rate source]
    S --> S2[Raw PPG, feature subsets, all ages]
    S --> S3[Calibration budget and gap]
    P --> T[Transfer and subgroups]
    T --> T1[Cross-source, large changes, variability terciles]
    P --> U[Bootstrap stability: done]
    P --> W[Pending: full inventory, independent beat detection,<br/>looser BP limits, exploratory CNN]
```
