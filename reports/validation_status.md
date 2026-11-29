# Validation status

As of 29 November 2026.

## Done

- Primary and secondary analyses under the frozen protocol
- 17 leakage and QA checks, all passed ([audit](supplementary/leakage_audit.md))
- 9 unit tests
- Participant bootstrap stability ([values](../results/tables/extras.json))
- [Chronology](supplementary/chronology_audit.md), [label](supplementary/label_validation.md) and [data](supplementary/data_audit.md) audits

## Pending

| Item | Why it is pending |
| --- | --- |
| Segment-level inventory of the 1,665 unprocessed subjects | Raw-file pass stopped on the Google Drive download quota |
| Independent beat detection to check BP labels | Same |
| Looser BP limits (SBP 40 to 280, DBP 20 to 180, pulse pressure 5+; set after primary results were known, before any looser-limit result) | Same |
| Compact CNN, optional and exploratory | Needs the waveform cache from the same pass, and a GPU |

None of these is reported as completed anywhere in this repository. The primary result does not depend on them, but they could change how confident one should be in the labels and the cohort description.

## When they are run

Update this file, the report sections "Robustness" and "Deviations", `results/tables/`, and the figures (`python scripts/make_figures.py`), then run `python scripts/check_repository.py`.
