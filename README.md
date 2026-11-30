# Does PPG morphology help track blood pressure change?

**Incremental value of PPG pulse morphology for calibrated, within-participant blood pressure change tracking across two PulseDB-derived datasets.**

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Unit of analysis](https://img.shields.io/badge/unit%20of%20analysis-participant-informational)
![Status](https://img.shields.io/badge/status-research%20benchmark-orange)
![Clinical validation](https://img.shields.io/badge/clinical%20validation-none-lightgrey)

> **Central question.** After a short calibration, does the shape of the PPG pulse tell us something about how blood pressure has changed that the calibration value, the elapsed time and the heart rate do not?

## Contents

- [Overview](#overview)
- [Motivation](#motivation)
- [Research question and hypotheses](#research-question-and-hypotheses)
- [Data](#data)
- [Method](#method)
- [Results](#results)
- [Robustness](#robustness)
- [Interpretation](#interpretation)
- [Limitations](#limitations)
- [Validation status](#validation-status)
- [Reproducibility](#reproducibility)
- [Repository layout](#repository-layout)
- [Citation, licences and acknowledgments](#citation-licences-and-acknowledgments)

## Overview

```mermaid
flowchart LR
    A[PulseDB v2.0<br/>MIMIC-III and VitalDB derived] --> B[Eligibility and<br/>chronology checks]
    B --> C[Calibration<br/>first 3 usable segments]
    C --> D[5 minute gap]
    D --> E[Later evaluation<br/>segments]
    E --> F[M2: calibration BP<br/>+ time + HR]
    E --> G[M4: M2<br/>+ PPG morphology]
    F --> H[Participant-level MAE<br/>paired difference, per source]
    G --> H
```

| Test participants, SBP change | MIMIC | VitalDB |
| --- | ---: | ---: |
| MAE without morphology (M2), mmHg | 12.54 | 14.17 |
| MAE with morphology (M4), mmHg | **11.39** | **12.12** |
| MAE reduction (95% CI), mmHg | 1.15 (0.73 to 1.57) | 2.05 (1.57 to 2.51) |
| Participants improved | 62% | 72% |
| Test participants | 300 | 300 |

Lower MAE is better. Remaining error is 11 to 12 mmHg: this is **not** a blood pressure monitor and has had no clinical validation.

## Motivation

A cuff reading can anchor a blood pressure estimate, but pressure then changes. A PPG signal is only useful for tracking if it adds information about that change beyond what is already known for free: the calibration reading, how long ago it was taken, and heart rate. This project measures that increment. It does not propose a deployable monitor and does not claim to have invented calibration or BP tracking.

## Research question and hypotheses

The protocol was frozen before any model was fitted on this cohort: [docs/research_protocol.md](docs/research_protocol.md).

| Role | Statement |
| --- | --- |
| Primary question | Does adding PPG morphology (M4) reduce participant-level MAE of SBP change compared with calibration BP, time and heart rate (M2)? |
| Primary support rule | In **both** sources: mean reduction of at least 1 mmHg, 95% bootstrap CI excluding zero, still a reduction after removing the 5% most favourable participants, more than half improved, QA passed. |
| Secondary | DBP, calibration budget, calibration-to-evaluation gap, large changes, cross-source transfer, sensitivity analyses. |
| Exploratory | Feature importance (run); compact CNN on raw PPG (**not run**). |

The 1 mmHg threshold is a project criterion, not a clinical one. Details: [docs/research_question.md](docs/research_question.md).

## Data

[PulseDB v2.0](https://github.com/pulselabteam/PulseDB) is **not included or redistributed here**.

| Source | Setting | Licence of derived files | Subject files | Files read at segment level | Used (train / validation / test) |
| --- | --- | --- | ---: | ---: | --- |
| MIMIC-III derived | intensive care | ODbL 1.0 | 2,423 | 1,920 | 900 / 300 / 300 |
| VitalDB derived | surgery | CC BY-NC-SA 4.0 (non-commercial) | 2,938 | 1,776 | 900 / 300 / 300 |

Participants were processed in a seeded random order until 1,500 eligible adults per source were reached. See [docs/diagrams/dataset_split.md](docs/diagrams/dataset_split.md) and [docs/data_dictionary.md](docs/data_dictionary.md).

## Method

### Calibration comes strictly before evaluation

```mermaid
flowchart LR
    C["Calibration<br/>earliest 3 plausible segments (10 s each)"] --> G["Gap<br/>at least 5 minutes"] --> E["Evaluation<br/>20 to 200 later segments, same case"]
```

### Model comparison

| Model | Calibration BP | Elapsed time | PPG heart rate | PPG morphology |
| --- | :---: | :---: | :---: | :---: |
| M0 (predict no change) | | | | |
| M1 | yes | yes | | |
| **M2 (baseline)** | yes | yes | yes | |
| M3 | yes | yes | | yes |
| **M4** | yes | yes | yes | yes |

- **Target:** SBP (or DBP) of a later segment minus the mean of the calibration values.
- **Models:** ridge regression and histogram gradient boosting compared on validation participants; boosting with a quadratic time term was chosen and saved before test metrics.
- **Inference:** error is averaged within each participant, then compared as paired differences with 10,000 participant bootstrap resamples and Holm-corrected sign-flip tests. Segments are never treated as independent.

Full description: [docs/methodology.md](docs/methodology.md), [docs/evaluation_protocol.md](docs/evaluation_protocol.md).

## Results

![SBP MAE with and without morphology](figures/results/sbp_mae_comparison.png)

![MAE reduction with confidence intervals](figures/results/gain_with_ci.png)

The result is **practically supportive** under the prespecified rule. In MIMIC the interval includes reductions smaller than 1 mmHg, so a reduction of at least 1 mmHg is not established with 95% confidence there.

![Distribution of per-participant gains](figures/results/participant_gain_distribution.png)

Many participants got **worse** with morphology added (38% in MIMIC, 28% in VitalDB).

All SBP models (participant-level MAE, mmHg):

| Model | MIMIC | VitalDB |
| --- | ---: | ---: |
| M0 no change | 14.04 | 19.13 |
| M1 calibration BP + time | 12.96 | 14.50 |
| M2 + heart rate | 12.54 | 14.17 |
| M3 + morphology, no heart rate | 11.46 | 12.18 |
| M4 + heart rate + morphology | 11.39 | 12.12 |

DBP (secondary): the reduction from M2 to M4 is 0.50 mmHg (MIMIC) and 0.90 mmHg (VitalDB). See [the figure](figures/results/dbp_mae_comparison.png).

## Robustness

![Sensitivity analyses](figures/robustness/sensitivity_analyses.png)

| Check | What was seen |
| --- | --- |
| Ridge instead of boosting | MIMIC reduction falls to 0.84 mmHg; VitalDB 1.16 mmHg. |
| Remove the 5% who gained most | MIMIC 0.69 mmHg; VitalDB 1.53 mmHg. |
| [Calibration budget](figures/robustness/calibration_budget.png) 1 to 30 segments | VitalDB 1.59 to 2.14 mmHg; MIMIC 0.78 to 1.22 mmHg. |
| [Gap](figures/robustness/calibration_gap.png) 0 or 10 minutes | Close to the 5 minute result. |
| [Changes of 10 mmHg or more](figures/robustness/large_change.png) | Correct direction rises from 70% to 78% (MIMIC) and 76% to 85% (VitalDB). |
| [Train on one source, test on the other](figures/robustness/cross_source.png) | Morphology still helps relative to M2. But M2 trained on VitalDB is worse on MIMIC than predicting no change. |
| Low-variability MIMIC participants | Predicting no change (8.45) is nearly as good as M4 (8.20). |

Every sensitivity analysis that was run favoured morphology; the size depends on the source and the modelling choices. [Validation diagram](docs/diagrams/validation.md) · [leakage audit: 17 of 17 checks passed](reports/supplementary/leakage_audit.md).

## Interpretation

PPG morphology showed incremental value for within-participant SBP-change tracking in both datasets. The evidence was stronger in the VitalDB-derived cohort; the MIMIC-derived improvement was more sensitive to modelling choices and to the participants who gained most. The study cannot say why the sources differ, and permutation importance does not give physiological explanations.

## Limitations

- Labels come from **invasive** arterial pressure, not a cuff.
- PulseDB's quality selection, including PPG to ABP correlation, favours clean and related signals. The gain may be smaller on unselected PPG.
- Intensive care and surgery differ in ways this study does not separate.
- Errors remain substantial (11 to 12 mmHg for SBP change).
- No clinical validation and no earlobe-cuff evaluation; no claim beyond these two datasets.
- Calibration and evaluation come from one recording case; nothing here speaks to recalibration over days.

Full list: [docs/limitations.md](docs/limitations.md).

## Validation status

| Item | Status |
| --- | --- |
| Frozen-protocol primary and secondary analyses | Done |
| Leakage audit, unit tests, bootstrap stability | Done |
| Segment-level inventory of the 1,665 unprocessed subjects | **Pending** |
| Independent beat detection to check BP labels | **Pending** |
| Looser BP plausibility limits | **Pending** |
| Compact CNN (optional, exploratory) | **Pending** |

See [reports/validation_status.md](reports/validation_status.md).

## Reproducibility

```bash
pip install -r requirements.txt
python -m pytest -q tests           # no PulseDB data needed
python scripts/make_figures.py      # figures from the saved aggregate results
python scripts/check_repository.py  # links, numbers and privacy checks
```

Re-running the study needs PulseDB and a list of 50 previously analysed subject IDs that is not published here, so the exact split cannot be rebuilt from this repository alone. See [docs/reproducibility.md](docs/reproducibility.md).

## Repository layout

```text
src/         extraction, features, calibration split, models, evaluation
configs/     protocol constants and the frozen model selection
tests/       unit tests on synthetic data
scripts/     figure generation and repository checks
results/     aggregate tables and metrics only (no participant rows)
figures/     generated from results/
docs/        protocol, methodology, data dictionary, diagrams
reports/     research summary, technical report, interim record, audits
notebooks/   walk-through of the aggregate results
```

## Citation, licences and acknowledgments

- **Cite this repository** using [CITATION.cff](CITATION.cff).
- **Data:** Wang et al., *PulseDB*, Frontiers in Digital Health, 2023 ([article](https://pmc.ncbi.nlm.nih.gov/articles/PMC9944565/)), built from MIMIC-III and VitalDB. Follow their licences.
- **Code licence:** MIT; see [LICENSE](LICENSE).
- **Related work:** [docs/literature_review.md](docs/literature_review.md) (focused search, verify before citing).
