"""Frozen-protocol analysis. Selection is written to disk before any test metric is computed."""
import json
import os
import sys
import numpy as np
import pandas as pd
from src.calibration.splits import load_shards
from src.models.tables import build, feature_list, MODELS, TIME
from src.models.fit import fit, participant_mae
from src.statistics.participant import summarize, holm, verdict, bootstrap_ci

SPLITS = ['train', 'validation', 'test']


def load(root):
    rows = load_shards(root, 'rows.parquet')
    split = {}
    for n in SPLITS:
        split.update({u: n for u in pd.read_csv(os.path.join(root, 'splits/%s_ids.csv' % n)).uid})
    minor = pd.read_csv(os.path.join(root, 'splits/minor_sensitivity_ids.csv'))
    return rows, split, dict(zip(minor.uid, minor.split))


def parts(table, split):
    s = table.uid.map(split)
    return {n: table[s == n] for n in SPLITS}


def run_models(p, time, family, cfg, target, models=MODELS, params=None, **kw):
    """Returns per-participant test MAE for M0 and requested models, plus fitted objects."""
    test = p['test']
    mae = {'M0': participant_mae(test, 0.0, target)}
    fitted = {}
    for m in models:
        feats = feature_list(m, time, **kw)
        est, prm, score = fit(p['train'], p['validation'], feats, target, family, cfg['seed'], (params or {}).get(m))
        fitted[m] = dict(est=est, params=prm, val_mae=score, features=feats)
        mae[m] = participant_mae(test, est.predict(test[feats]), target)
    out = pd.DataFrame(mae)
    out['source'] = test.groupby('uid').source.first()
    return out, fitted


def primary_summary(mae, cfg, a='M4', b='M2'):
    by = {s: summarize(g[a] - g[b], cfg) for s, g in mae.groupby('source')}
    for s, p in zip(by, holm([v['p_signflip'] for v in by.values()])):
        by[s]['p_holm'] = p
    return by


def model_table(mae):
    return mae.groupby('source')[['M0'] + [m for m in MODELS if m in mae]].agg(['mean', 'median']).round(3)


def select(rows, split, cfg, root):
    """Choose time representation (M1 ridge) and algorithm family using validation participants only."""
    t = build(rows, cfg)
    p = parts(t, split)
    time_scores = {k: fit(p['train'], p['validation'], feature_list('M1', k), 'd_sbp', 'ridge', cfg['seed'])[2] for k in TIME}
    time = min(time_scores, key=time_scores.get)
    fam = {}
    for f in ['ridge', 'hgb']:
        fam[f] = {m: fit(p['train'], p['validation'], feature_list(m, time), 'd_sbp', f, cfg['seed'])[2] for m in ['M2', 'M4']}
    family = min(fam, key=lambda f: fam[f]['M2'] + fam[f]['M4'])
    sel = dict(time=time, time_val_mae=time_scores, family=family, family_val_mae=fam, rule='lowest validation M2+M4 mean participant MAE on delta SBP')
    json.dump(sel, open(os.path.join(root, 'configs/selection_frozen.json'), 'w'), indent=1)
    print('FROZEN SELECTION', sel, flush=True)
    return sel


def main(root):
    cfg = json.load(open(os.path.join(root, 'configs/primary.json')))
    rows, split, minor = load(root)
    res = os.path.join(root, 'results')
    out = lambda n: os.path.join(res, n)
    path = os.path.join(root, 'configs/selection_frozen.json')
    sel = json.load(open(path)) if os.path.exists(path) else select(rows, split, cfg, root)
    time, family = sel['time'], sel['family']
    R = {'selection': sel}

    def save():
        json.dump(R, open(out('tables/results.json'), 'w'), indent=1, default=float)

    primary_tab = build(rows, cfg)
    P = parts(primary_tab, split)
    R['cohort'] = {n: P[n].groupby('source').uid.nunique().to_dict() for n in SPLITS}
    fitted = {}
    for target in ['d_sbp', 'd_dbp']:
        mae, fitted[target] = run_models(P, time, family, cfg, target)
        mae.to_csv(out('participant_metrics/%s_%s.csv' % (target, family)))
        R[target] = {'table': {s: g.drop(columns='source').agg(['mean', 'median']).to_dict() for s, g in mae.groupby('source')},
                     'M4_vs_M2': primary_summary(mae, cfg),
                     'contrasts': {a + '_vs_' + b: primary_summary(mae, cfg, a, b) for a, b in [('M2', 'M1'), ('M3', 'M1'), ('M4', 'M1'), ('M1', 'M0'), ('M4', 'M0')]},
                     'params': {m: v['params'] for m, v in fitted[target].items()}}
        print(target, model_table(mae).to_string(), sep='\n', flush=True)
        if target == 'd_sbp':
            primary_mae = mae
    base_params = {m: v['params'] for m, v in fitted['d_sbp'].items()}  # secondary analyses reuse primary hyperparameters
    R['verdict'] = verdict(R['d_sbp']['M4_vs_M2'], cfg['practical_gain'])
    print('PRIMARY', R['d_sbp']['M4_vs_M2'], '\nVERDICT', R['verdict'], flush=True)
    save()

    def secondary(name, table, split_=split, t='d_sbp', fam=family, **kw):
        mae, _ = run_models(parts(table, split_), time, fam, cfg, t, models=['M2', 'M4'], params=base_params if fam == family else None, **kw)
        mae.to_csv(out('participant_metrics/%s.csv' % name))
        R.setdefault('sensitivity', {})[name] = primary_summary(mae, cfg)
        print(name, {s: (v['n'], round(v['mean'], 3), round(v['ci_low'], 3), round(v['ci_high'], 3)) for s, v in R['sensitivity'][name].items()}, flush=True)
        save()

    secondary('other_family', primary_tab, fam='ridge' if family == 'hgb' else 'hgb')
    secondary('gap0', build(rows, cfg, gap=0))
    secondary('gap10', build(rows, cfg, gap=10))
    secondary('strict_bp_limits', build(rows, cfg, limits=cfg['limits_strict']))
    secondary('ecg_hr', primary_tab, hr='ecg_hr')
    secondary('raw_ppg_morphology', primary_tab, prefix='raw_')
    secondary('timing_features_only', primary_tab, subset='timing')
    secondary('shape_features_only', primary_tab, subset='shape')
    secondary('all_ages', build(rows, cfg), split_=dict(split, **minor))

    # calibration budget: one common evaluation window after the 30th calibration segment
    R['calibration_budget'] = {}
    for k in [1, 3, 5, 10, 30]:
        p = parts(build(rows, cfg, k=k, common_k=cfg['k_max']), split)
        mae, _ = run_models(p, time, family, cfg, 'd_sbp', models=['M1', 'M2', 'M4'], params=base_params)
        mae.to_csv(out('participant_metrics/budget_k%d.csv' % k))
        R['calibration_budget'][k] = {s: dict(n=len(g), **{m: float(g[m].mean()) for m in ['M0', 'M1', 'M2', 'M4']},
                                              M4_minus_M2=summarize(g.M4 - g.M2, cfg)) for s, g in mae.groupby('source')}
        print('budget', k, R['calibration_budget'][k], flush=True)
        save()

    # large changes (threshold fixed in config)
    test = P['test']
    thr = cfg['large_change']
    big = test[test.d_sbp.abs() >= thr]
    R['large_change'] = {}
    for s, g in big.groupby('source'):
        row = dict(participants=int(g.uid.nunique()), of=int(test[test.source == s].uid.nunique()), segments=int(len(g)))
        for m in ['M1', 'M2', 'M4']:
            f = fitted['d_sbp'][m]
            pred = pd.Series(f['est'].predict(g[f['features']]), index=g.index)
            row[m] = dict(mae=float((g.d_sbp - pred).abs().groupby(g.uid).mean().mean()),
                          direction_accuracy=float((np.sign(pred) == np.sign(g.d_sbp)).groupby(g.uid).mean().mean()))
        row['M0_mae'] = float(g.d_sbp.abs().groupby(g.uid).mean().mean())
        R['large_change'][s] = row

    # variability terciles (descriptive only)
    sd = test.groupby('uid').d_sbp.std()
    R['variability_terciles'] = {}
    for s, g in primary_mae.groupby('source'):
        q = pd.qcut(sd.loc[g.index], 3, labels=['low', 'mid', 'high'])
        R['variability_terciles'][s] = {str(k): dict(n=len(v), **{m: float(v[m].mean()) for m in ['M0', 'M1', 'M2', 'M4']},
                                                     diff_ci=bootstrap_ci(v.M4 - v.M2, cfg['n_boot'], cfg['seed'])) for k, v in g.groupby(q, observed=True)}

    # cross-source transfer
    R['cross_source'] = {}
    for a, b in [('MIMIC', 'Vital'), ('Vital', 'MIMIC')]:
        p = {'train': P['train'][P['train'].source == a], 'validation': P['validation'][P['validation'].source == a],
             'test': test[test.source == b]}
        mae, _ = run_models(p, time, family, cfg, 'd_sbp', models=['M1', 'M2', 'M4'], params=base_params)
        R['cross_source'][a + '_to_' + b] = dict({m: float(mae[m].mean()) for m in ['M0', 'M1', 'M2', 'M4']}, M4_minus_M2=summarize(mae.M4 - mae.M2, cfg))
        print(a, '->', b, R['cross_source'][a + '_to_' + b], flush=True)

    # interpretation aid: permutation importance of M4 on validation participants
    from sklearn.inspection import permutation_importance
    f = fitted['d_sbp']['M4']
    v = P['validation'].sample(min(20000, len(P['validation'])), random_state=cfg['seed'])
    imp = permutation_importance(f['est'], v[f['features']], v.d_sbp, scoring='neg_mean_absolute_error', n_repeats=3, random_state=cfg['seed'])
    pd.DataFrame({'feature': f['features'], 'mae_increase': imp.importances_mean}).sort_values('mae_increase', ascending=False).to_csv(out('tables/feature_importance.csv'), index=False)
    primary_tab.drop(columns=['seg']).to_parquet(os.path.join(root, 'data/processed/primary_table.parquet'))
    save()


if __name__ == '__main__':
    main(sys.argv[1])
