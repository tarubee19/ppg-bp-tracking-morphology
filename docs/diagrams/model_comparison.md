# Model comparison

```mermaid
flowchart TD
    M0["M0: predict no change"]
    M1["M1: calibration BP + time"] --> M2["M2: M1 + heart rate"]
    M1 --> M3["M3: M1 + morphology"]
    M2 --> M4["M4: M2 + morphology"]
    M3 --> M4
    M2 == "primary comparison" === M4
```
