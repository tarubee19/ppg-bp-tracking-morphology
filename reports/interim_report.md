# Interim report: phase completion record

29 November 2026. Companion to final_report.md. All phases ran on a free Colab CPU runtime (2 cores). Times are UTC.

| Phase | Implemented and executed | Result | QA | Runtime | Open items |
| --- | --- | --- | --- | --- | --- |
| 1 Validation | Inventory, chronology, label and amplitude audits, exclusion log, unit tests | 0 chronology failures; labels reproduced; PPG rescaled per segment | 9 of 9 tests passed before the full run | Within extraction | Full-inventory detail; independent beat detection; looser limits |
| 2 Cohort and split | Seeded selection, frozen 60/20/20 split | 900/300/300 per source | All split checks passed; test gate of 300 met exactly | Extraction done 11:40; split 11:42 | None |
| 3 Features | PPG heart rate and 14 morphology features | No missing PPG features in the modelled rows | Unit tests | Within extraction | HR variability not used |
| 4 and 5 Models and primary | Ridge and boosting, M0 to M4, frozen selection | Practically supportive; MIMIC marginal | Selection saved before test metrics | Analysis 11:42 to 12:25 | None |
| 6 Secondary | DBP, budget, large change, terciles, cross-source, ages, gaps | See final report section 12 | Covered by audit | Within analysis | None |
| 7 Robustness | 17 leakage checks and sensitivity analyses | All checks passed | No leakage found | Ended 12:29 | Looser limits |
| 9 Reporting | Figures, audit documents, tables, reports | Written | Figures reviewed | Figures 12:31 | None |

Phase 8 (resumable, batched processing without raw copies) applied throughout. One early split attempt on a partial cohort was stopped by the 300-participant gate and wrote nothing.
