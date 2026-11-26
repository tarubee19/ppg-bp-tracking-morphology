# Research pipeline

```mermaid
flowchart TD
    A[PulseDB v2.0 subject files] --> B[Seeded participant order per source]
    B --> C[Chronology and label plausibility checks]
    C --> D[One case per participant]
    D --> E[PPG features: heart rate and morphology]
    E --> F[Frozen 60/20/20 participant split]
    F --> G[Choose time term and model family on validation]
    G --> H[Freeze selection]
    H --> I[Test: participant MAE, paired differences, bootstrap]
    I --> J[Leakage audit and sensitivity analyses]
```
