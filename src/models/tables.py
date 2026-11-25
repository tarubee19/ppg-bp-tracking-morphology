"""Build per-segment model tables from extracted rows for a given calibration budget and gap."""
import numpy as np
import pandas as pd
from src.features.ppg import MORPH
from src.calibration.select import plausible, SEG_S

TIME = {'linear': ['t'], 'quad': ['t', 't2'], 'log': ['logt']}
SUBSETS = {'all': MORPH, 'timing': ['rise_s', 'fall_s', 'peak_pos', 'w25_s', 'w50_s', 'w75_s', 'w50_frac'],
           'shape': ['sys_area', 'dia_area', 'area_ratio', 'up_slope', 'down_slope', 'skew', 'kurt']}
MODELS = ['M1', 'M2', 'M3', 'M4']


def feature_list(model, time, hr='hr', prefix='', subset='all'):
    base = ['base_sbp', 'base_dbp'] + TIME[time]
    hrf = [hr, 'd_' + hr]
    morph = [prefix + m for m in SUBSETS[subset]]
    morph = morph + ['d_' + m for m in morph]
    return {'M1': base, 'M2': base + hrf, 'M3': base + morph, 'M4': base + hrf + morph}[model]


def build(rows, cfg, k=3, gap=5, limits=None, common_k=None):
    """Calibration = first k plausible calibration-ranked segments. common_k fixes one evaluation window across budgets."""
    lim = limits or cfg['limits']
    r = rows[plausible(rows.sbp, rows.dbp, lim)].sort_values(['uid', 't0'])
    cols = [p + m for p in ('', 'raw_') for m in MORPH] + ['hr', 'ecg_hr']
    out = []
    for uid, g in r.groupby('uid', sort=False):
        cal_all = g[g.cal_rank > 0]
        need = common_k or k
        if len(cal_all) < need:
            continue
        cal = cal_all.iloc[:k]
        last = cal.t0.iloc[-1]
        start = cal_all.t0.iloc[need - 1]
        ev = g[g['ev%d' % gap] & (g.t0 >= start + SEG_S + gap * 60 - 0.02)]
        if len(ev) < cfg['min_eval']:
            continue
        base = {c: cal[c].mean() for c in cols}
        d = ev[['uid', 'source', 'seg', 't0', 'sbp', 'dbp'] + cols].copy()
        for c in cols:
            d['d_' + c] = d[c] - base[c]
        d['base_sbp'], d['base_dbp'] = cal.sbp.mean(), cal.dbp.mean()
        d['d_sbp'], d['d_dbp'] = d.sbp - d.base_sbp, d.dbp - d.base_dbp
        d['t'] = (d.t0 - last - SEG_S) / 60.0
        d['t2'], d['logt'] = d.t ** 2, np.log1p(d.t.clip(lower=0))
        d['last_cal_t0'] = last
        out.append(d)
    return pd.concat(out, ignore_index=True)
