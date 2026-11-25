"""Bootstrap stability, full inventory, independent label check, looser BP limits. Primary results are not modified."""
import os, sys, json, glob
import numpy as np, pandas as pd
from src.calibration.splits import load_shards
from src.models.tables import build
from src.evaluation.analysis import load, parts, run_models, primary_summary
from src.statistics.participant import bootstrap_ci
from src.data.extras import LOOSE


def cat(root, pat, reader):
    fs = sorted(glob.glob(os.path.join(root, 'data/extras', pat)))
    d = []
    for f in fs:
        try:
            d.append(reader(f))
        except pd.errors.EmptyDataError:
            pass
    return pd.concat(d, ignore_index=True)


def main(root):
    cfg = json.load(open(os.path.join(root, 'configs/primary.json')))
    R = json.load(open(os.path.join(root, 'results/tables/results.json')))
    out = os.path.join(root, 'results/tables')
    E = {}

    def save():
        json.dump(E, open(os.path.join(out, 'extras.json'), 'w'), indent=1, default=float)

    # 1 bootstrap stability
    mae = pd.read_csv(os.path.join(root, 'results/participant_metrics/d_sbp_%s.csv' % R['selection']['family']))
    E['bootstrap_stability'] = {}
    for s, g in mae.groupby('source'):
        d = (g.M4 - g.M2).to_numpy()
        ci = np.array([bootstrap_ci(d, cfg['n_boot'], k) for k in range(50)])
        rng = np.random.default_rng(cfg['seed'])
        means = np.concatenate([d[rng.integers(0, len(d), (1000, len(d)))].mean(1) for _ in range(100)])
        E['bootstrap_stability'][s] = dict(n=len(d), seeds=50, ci_low_range=[ci[:, 0].min(), ci[:, 0].max()],
            ci_high_range=[ci[:, 1].min(), ci[:, 1].max()], fraction_resamples_gain_at_least_1=float((means <= -1).mean()),
            fraction_resamples_improved=float((means < 0).mean()),
            by_n_boot={n: bootstrap_ci(d, n, cfg['seed']) for n in (1000, 5000, 50000)})
    save(); print('bootstrap', E['bootstrap_stability'], flush=True)

    # 2 inventory
    meta = cat(root, 'x_*_meta.csv', pd.read_csv)
    info = load_shards(root, 'info.csv')[['uid', 'eligible', 'reason']]
    inv = meta.merge(info, on='uid', how='left')
    inv.to_csv(os.path.join(root, 'data/metadata/dataset_inventory_full.csv'), index=False)
    E['inventory'] = {s: dict(files=len(g), read_errors=int(g.read_error.fillna('').ne('').sum()),
        segments=int(g.n_segments.sum()), median_segments=float(g.n_segments.median()),
        single_segment=int((g.n_segments == 1).sum()), cases=int(g.n_cases.sum()),
        age_missing=int(g.age.isna().sum()), age_under_18=int((g.age < 18).sum()), age_median=float(g.age.median()),
        sbp_missing_segments=int((g.n_segments - g.n_sbp).sum()), dbp_missing_segments=int((g.n_segments - g.n_dbp).sum()),
        not_1250_samples=int((g.ppg_samples != 1250).sum())) for s, g in inv.groupby('source')}
    save(); print('inventory', E['inventory'], flush=True)

    # 3 independent beat detection against released labels and peak positions
    lab = cat(root, 'x_*_labels.csv', pd.read_csv)
    lab.to_csv(os.path.join(out, 'label_check_independent.csv'), index=False)
    E['label_check'] = {}
    for s, g in lab.groupby('source'):
        r = dict(segments=len(g), participants=int(g.uid.nunique()), no_beats_detected=int((g.det_peaks == 0).sum()),
                 wrong_length=int((g.samples != 1250).sum()),
                 peak_sensitivity=float(g.matched_peaks.sum() / g.rel_peaks.sum()), peak_precision=float(g.matched_peaks.sum() / g.det_peaks.sum()),
                 turn_sensitivity=float(g.matched_turns.sum() / g.rel_turns.sum()), turn_precision=float(g.matched_turns.sum() / g.det_turns.sum()))
        for k in ('sbp', 'dbp'):
            e = (g[k + '_det'] - g[k]).dropna()
            r[k] = dict(mean_abs_diff=float(e.abs().mean()), median_abs_diff=float(e.abs().median()), bias=float(e.mean()),
                        within_2=float((e.abs() <= 2).mean()), within_5=float((e.abs() <= 5).mean()))
        E['label_check'][s] = r
    save(); print('labels', E['label_check'], flush=True)

    # 4 looser plausibility limits (frozen split, same model settings)
    rows, split, _ = load(root)
    new = cat(root, 'x_*_loose.parquet', pd.read_parquet)
    li = cat(root, 'x_*_looseinfo.csv', pd.read_csv)
    rows2 = pd.concat([rows[~rows.uid.isin(set(li.uid))], new], ignore_index=True)
    t = build(rows2, cfg, limits=LOOSE)
    base = {m: R['d_sbp']['params'][m] for m in ('M2', 'M4')}
    m, _ = run_models(parts(t, split), R['selection']['time'], R['selection']['family'], cfg, 'd_sbp', models=['M2', 'M4'], params=base)
    m.to_csv(os.path.join(root, 'results/participant_metrics/loose_bp_limits.csv'))
    E['loose_bp_limits'] = dict(limits=LOOSE, reextracted=len(li), no_longer_eligible=int((~li.eligible.astype(bool)).sum()),
                                M4_minus_M2=primary_summary(m, cfg))
    save(); print('loose', E['loose_bp_limits'], '\nEXTRAS_ANALYSIS_DONE', flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
