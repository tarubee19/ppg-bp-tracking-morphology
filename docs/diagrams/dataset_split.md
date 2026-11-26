# Dataset and split

```mermaid
flowchart TD
    subgraph MIMIC["MIMIC-III derived"]
        A1[2,423 subject files] --> B1[1,920 read in seeded order] --> C1[1,500 eligible adults] --> D1[Train 900 / Validation 300 / Test 300]
    end
    subgraph VITAL["VitalDB derived"]
        A2[2,938 subject files] --> B2[1,776 read in seeded order] --> C2[1,500 eligible adults] --> D2[Train 900 / Validation 300 / Test 300]
    end
    X["50 previously modelled subjects:<br/>barred from test (24 in train or validation)"] -.-> D1
    X -.-> D2
```

Outcomes among files read (any age):

| Outcome | MIMIC | VitalDB |
| --- | ---: | ---: |
| Eligible | 1,532 | 1,519 |
| No eligible case | 325 | 198 |
| Single segment only | 62 | 59 |
| Age missing | 1 | 0 |

Minors are excluded from the primary analysis and included in the "all ages" sensitivity analysis.
