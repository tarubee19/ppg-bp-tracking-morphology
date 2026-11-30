# Reproducibility

## Without PulseDB

```bash
pip install -r requirements.txt
python -m pytest -q tests
python scripts/make_figures.py
python scripts/check_repository.py
```

## Full re-run

1. Obtain PulseDB v2.0 from its authors and accept its licences. Layout: `RAW/PulseDB_MIMIC/*.mat`, `RAW/PulseDB_Vital/*.mat` (about 636 GB in total).
2. Provide `splits/prior_exposure_ids.csv` with one column `uid` listing the 50 previously analysed subjects. It is not published.
3. Create the output folders `data/processed`, `data/metadata`, `splits`, `results/participant_metrics`, `results/figures` and `docs`.
4. Run:

```bash
python -m src.data.cohort . RAW
python -m src.calibration.splits . RAW
python -m src.evaluation.analysis .
python -m src.evaluation.audit .
python -m src.evaluation.report .
```

`analysis` reuses `configs/selection_frozen.json` if present. `report` rewrites audit documents in `docs/` and pipeline figures in `results/figures/` (those figures include individual trajectories and are git-ignored).

## Limits on exact reproduction

- Without the 50-subject list the split cannot be rebuilt exactly.
- Library versions were not pinned at run time.
- The original run used a free Colab CPU runtime (2 cores): extraction took several hours, analysis about 45 minutes.
- `src/data/extras.py`, `src/evaluation/extras_analysis.py` and `src/evaluation/cnn_exploratory.py` belong to pending work; only the bootstrap part has run. The CNN script also needs `torch`, and `extras.py` needs `scipy`.
