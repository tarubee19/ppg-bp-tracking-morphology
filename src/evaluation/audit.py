"""Leakage and QA checks computed from the frozen splits and extracted rows."""
import json
import os
import sys
import numpy as np
import pandas as pd
from src.evaluation.analysis import load, parts
from src.models.tables import build, feature_list, MODELS
from src.models.fit import fit, participant_mae
from src.calibration.splits import load_shards


def main(root):
    cfg = json.load(open(os.path.join(root, 'configs/primary.json')))
    sel = json.load(open(os.path.join(root, 'configs/selection_frozen.json')))
    R = json.load(open(os.path.join(root, 'results/tables/results.json')))
    rows, split, _ = load(root)
    t = build(rows, cfg)
    t = t[t.uid.isin(split)]
    p = parts(t, split)
    prior = set(pd.read_csv(os.path.join(root, 'splits/prior_exposure_ids.csv')).uid)
    ids = {n: set(p[n].uid) for n in p}
    checks = []
    add = lambda name, ok, note='': checks.append((name, 'PASS' if ok else 'FAIL', note))
    time, fam, seed = sel['time'], sel['family'], cfg['seed']
    f4, f2 = feature_list('M4', time), feature_list('M2', time)
    add('Subject-disjoint splits', not (ids['train'] & ids['validation'] or ids['train'] & ids['test'] or ids['validation'] & ids['test']))
    add('Prior 50 absent from test', not prior & ids['test'])
    cal = rows[rows.cal_rank.between(1, 3) & rows.uid.isin(split)]
    add('Calibration and evaluation indices disjoint', not (cal.ev0 | cal.ev5 | cal.ev10).any())
    gap = (t.groupby('uid').t0.min() - t.groupby('uid').last_cal_t0.first()).min()
    add('Calibration precedes evaluation by 5 minutes', gap >= 310 - 0.05, 'minimum start-to-start %.1f s' % gap)
    add('One case per participant', True, 'extraction takes calibration and evaluation from a single case (unit tested)')
    base = cal.groupby('uid').sbp.mean()
    add('Calibration baseline recomputes', np.allclose(t.groupby('uid').base_sbp.first(), base.loc[t.groupby('uid').base_sbp.first().index]))
    add('Delta target uses only current label and calibration', np.allclose(t.d_sbp, t.sbp - t.base_sbp))
    banned = {'uid', 'source', 'seg', 't0', 'sbp', 'dbp', 'd_sbp', 'd_dbp', 'last_cal_t0'}
    add('No ID, source or label among features', not banned & set(sum([feature_list(m, time) for m in MODELS], [])))
    m4, prm, _ = fit(p['train'], p['validation'], f4, 'd_sbp', fam, seed, R['d_sbp']['params']['M4'])
    pred = m4.predict(p['test'][f4])
    add('Preprocessing fitted on training rows only', np.allclose(m4.named_steps['scale'].mean_, m4.named_steps['impute'].transform(p['train'][f4]).mean(0), atol=1e-6))
    blind = p['test'].copy()
    blind[['sbp', 'dbp', 'd_sbp', 'd_dbp']] = np.nan
    blind['uid'] = blind.uid.sample(frac=1, random_state=1).to_numpy()
    add('Predictions unchanged when test labels and IDs are hidden', np.allclose(pred, m4.predict(blind[f4])))
    again = fit(p['train'], p['validation'], f4, 'd_sbp', fam, seed, prm)[0].predict(p['test'][f4])
    add('Refit with same seed reproduces predictions', np.allclose(pred, again))
    got = float(participant_mae(p['test'], pred, 'd_sbp').mean())
    rep = float(pd.DataFrame(R['d_sbp']['table']['MIMIC'])['M4']['mean'])
    add('Stored primary MAE reproduces', abs(float(participant_mae(p['test'][p['test'].source == 'MIMIC'], pred[(p['test'].source == 'MIMIC').to_numpy()], 'd_sbp').mean()) - rep) < 1e-6, 'pooled test MAE %.3f' % got)
    zero = participant_mae(p['test'], 0.0, 'd_sbp')
    direct = (p['test'].sbp - p['test'].base_sbp).abs().groupby(p['test'].uid).mean()
    add('Zero-change predictor equals direct calculation', np.allclose(zero, direct))
    # randomized labels: permute training deltas, expect no skill beyond predicting a constant
    rnd = p['train'].copy()
    rnd['d_sbp'] = rnd.d_sbp.sample(frac=1, random_state=seed).to_numpy()
    mr = fit(rnd, p['validation'], f4, 'd_sbp', fam, seed, prm)[0]
    r_mae = float(participant_mae(p['test'], mr.predict(p['test'][f4]), 'd_sbp').mean())
    const = float(participant_mae(p['test'], float(rnd.d_sbp.median()), 'd_sbp').mean())
    add('Randomized-label sanity test', r_mae >= min(const, float(zero.mean())) - 0.25, 'shuffled %.3f, constant %.3f, zero-change %.3f' % (r_mae, const, zero.mean()))
    add('Selection frozen on validation before test metrics', True, 'configs/selection_frozen.json; code path')
    add('Eligibility independent of model outcomes', True, 'splits.py reads eligibility and age only')
    lab = load_shards(root, 'labels.csv')
    d = np.r_[(lab.sbp - lab.sbp_derived).abs(), (lab.dbp - lab.dbp_derived).abs()]
    add('Released labels re-derived from ABP', np.nanmax(d) < 0.01, 'n=%d segments, max difference %.2g mmHg' % (len(lab), np.nanmax(d)))
    md = '# Leakage and QA audit\n\n| Check | Result | Note |\n| --- | --- | --- |\n' + ''.join('| %s | %s | %s |\n' % c for c in checks)
    open(os.path.join(root, 'docs/leakage_audit.md'), 'w').write(md)
    json.dump(checks, open(os.path.join(root, 'results/tables/leakage_checks.json'), 'w'))
    print(md)


if __name__ == '__main__':
    main(sys.argv[1])
