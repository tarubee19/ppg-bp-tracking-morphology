# Calibration-to-evaluation timeline

One recording case per participant. Segments are 10 s long.

```mermaid
flowchart LR
    C1[Calibration 1] --> C2[Calibration 2] --> C3[Calibration 3] --> G["Gap: at least 5 min<br/>(0 and 10 min as sensitivity)"] --> E["Evaluation: 20 to 200 segments<br/>spread over the rest of the case"]
    C3 -. "time t is measured from here" .-> E
```

The calibration segments are the earliest three with plausible labels and usable PPG features; they need not be adjacent.
