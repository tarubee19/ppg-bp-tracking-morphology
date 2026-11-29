# Decision log (29 November 2026)

- Recovered the 50 earlier subjects from the feature cache, subject summary and split file (25 MIMIC, 25 VitalDB). All three agree.
- File inventory records names and sizes only; opening all 5,361 files over Drive was too slow.
- Source label excluded from features; models pooled across sources.
- HR model uses current HR and change from calibration HR; morphology is built the same way.
- Algorithm family and time representation chosen on validation participants and saved before test metrics.
- Before any model was fitted: secondary analyses reuse primary hyperparameters (compute limit).
- Stricter BP limits are tested as sensitivity; looser limits were not (would need re-extraction).
- Raw-PPG (PPG_Raw) morphology is the alternate preprocessing check.
- CNN not run (optional and exploratory).
- A first split attempt ran on a partial cohort after an interrupted cell; the 300-participant gate stopped it and wrote no split or result.
- Before the real run: whole pipeline exercised on synthetic data; fixed an audit bug (restrict checks to split participants).
- Extraction workers raised from 12 to 24; participant order and results do not depend on worker count.

- Looser BP limits for the pending sensitivity analysis: SBP 40-280, DBP 20-180, pulse pressure 5+. Set after the primary results were known and before any looser-limit result.
- The second raw-file pass stopped on the Google Drive download quota; partial batches were deleted and a stop-on-read-errors guard was added to src/data/extras.py.
