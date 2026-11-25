"""Tables, figures and data audit documents, all computed from stored outputs."""
import json
import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.evaluation.analysis import load, parts
from src.models.tables import build
from src.calibration.splits import load_shards


def md_table(df):
    cols = list(df.columns)
    lines = ['| ' + ' | '.join(map(str, cols)) + ' |', '| ' + ' | '.join('---' for _ in cols) + ' |']
    lines += ['| ' + ' | '.join('%.3f' % v if isinstance(v, (float, np.floating)) else str(v) for v in r) + ' |' for r in df.itertuples(index=False)]
    return '\n'.join(lines) + '\n'


def main(root):
    cfg = json.load(open(os.path.join(root, 'configs/primary.json')))
    R = json.load(open(os.path.join(root, 'results/tables/results.json')))
    sel = R['selection']
    fig = lambda n: os.path.join(root, 'results/figures', n)
    tab = lambda n: os.path.join(root, 'results/tables', n)
    doc = lambda n, s: open(os.path.join(root, 'docs', n), 'w').write(s)
    rows, split, _ = load(root)
    info = load_shards(root, 'info.csv')
    excl = load_shards(root, 'excl.csv')
    lab = load_shards(root, 'labels.csv')
    t = build(rows, cfg)
    t['split'] = t.uid.map(split)
    t = t[t.split.notna()]
    mae = pd.read_csv(tab('../participant_metrics/d_sbp_%s.csv' % sel['family']), index_col=0)

    # tables
    person = t.groupby('uid').agg(source=('source', 'first'), split=('split', 'first'), base_sbp=('base_sbp', 'first'), base_dbp=('base_dbp', 'first'),
                                  sd_dsbp=('d_sbp', 'std'), sd_ddbp=('d_dbp', 'std'), n_eval=('seg', 'size'))
    stats = person.groupby(['source', 'split'])[['base_sbp', 'base_dbp', 'sd_dsbp', 'sd_ddbp', 'n_eval']].median().reset_index()
    stats.to_csv(tab('baseline_and_variability.csv'), index=False)
    elig = info.assign(outcome=np.where(info.eligible, 'eligible', info.reason.fillna('').str.split(':').str[0])).groupby(['source', 'outcome']).size().reset_index(name='participants')
    elig.to_csv(tab('eligibility.csv'), index=False)
    ex = excl.groupby(['source', 'reason']).size().reset_index(name='count')
    ex.to_csv(tab('exclusions.csv'), index=False)
    fm = t[['hr', 'ecg_hr'] + [c for c in ['rise_s', 'fall_s', 'peak_pos', 'w25_s', 'w50_s', 'w75_s', 'w50_frac', 'sys_area', 'dia_area', 'area_ratio', 'up_slope', 'down_slope', 'skew', 'kurt']]]
    fm.corr().to_csv(tab('feature_correlation.csv'))
    stab = pd.DataFrame({'missing_fraction': fm.isna().mean(), 'between_participant_sd': fm.groupby(t.uid).median().std(),
                         'median_within_participant_sd': fm.groupby(t.uid).std().median()})
    stab.to_csv(tab('feature_missingness_stability.csv'))

    # figures
    def save(name):
        plt.tight_layout()
        plt.savefig(fig(name), dpi=150)
        plt.close()
    src = ['MIMIC', 'Vital']
    f, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    for a, c in zip(ax, ['sbp', 'dbp']):
        for s in src:
            a.hist(t[t.source == s][c], bins=80, histtype='step', density=True, label=s)
        a.set_xlabel(c.upper() + ' (mmHg)')
        a.legend()
    save('bp_distribution.png')
    for s in src:
        plt.hist(person[person.source == s].sd_dsbp.dropna(), bins=40, histtype='step', label=s)
    plt.xlabel('Within-participant SBP SD (mmHg)')
    plt.ylabel('participants')
    plt.legend()
    save('within_participant_variability.png')
    f, ax = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
    for a, s in zip(ax, src):
        g = mae[mae.source == s]
        a.boxplot([g[m] for m in ['M0', 'M1', 'M2', 'M3', 'M4']], showfliers=False)
        a.set_xticklabels(['M0', 'M1', 'M2', 'M3', 'M4'])
        a.set_title(s)
    ax[0].set_ylabel('participant MAE, delta SBP (mmHg)')
    save('primary_mae_by_model.png')
    f, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    for a, s in zip(ax, src):
        g = mae[mae.source == s]
        d = g.M4 - g.M2
        a.hist(d, bins=50)
        a.axvline(0, color='k', lw=1)
        a.axvline(d.mean(), color='r', lw=1)
        a.set_title(s)
        a.set_xlabel('MAE(M4) - MAE(M2), mmHg')
    save('paired_differences.png')
    ks = [int(k) for k in R['calibration_budget']]
    f, ax = plt.subplots(1, 2, figsize=(9, 3.5), sharey=True)
    for a, s in zip(ax, src):
        for m in ['M0', 'M1', 'M2', 'M4']:
            a.plot(ks, [R['calibration_budget'][str(k)][s][m] for k in ks], marker='o', label=m)
        a.set_title(s)
        a.set_xlabel('calibration segments')
    ax[0].set_ylabel('mean participant MAE (mmHg)')
    ax[0].legend()
    save('calibration_budget.png')
    f, ax = plt.subplots(1, 2, figsize=(9, 3.5), sharey=True)
    for a, s in zip(ax, src):
        for m in ['M0', 'M2', 'M4']:
            a.plot(['low', 'mid', 'high'], [R['variability_terciles'][s][q][m] for q in ['low', 'mid', 'high']], marker='o', label=m)
        a.set_title(s)
    ax[0].set_ylabel('mean participant MAE (mmHg)')
    ax[0].legend()
    save('variability_terciles.png')
    names = list(R['cross_source'])
    vals = [R['cross_source'][n] for n in names]
    x = np.arange(len(names))
    for i, m in enumerate(['M0', 'M1', 'M2', 'M4']):
        plt.bar(x + 0.2 * i, [v[m] for v in vals], 0.2, label=m)
    plt.xticks(x + 0.3, names)
    plt.ylabel('mean participant MAE (mmHg)')
    plt.legend()
    save('cross_source.png')
    imp = pd.read_csv(tab('feature_importance.csv')).head(12)
    plt.barh(imp.feature[::-1], imp.mae_increase[::-1])
    plt.xlabel('validation MAE increase when permuted (mmHg)')
    save('feature_importance.png')

    # representative participants: the 25th, 50th and 75th percentile of M4 error, per source (no hand picking)
    from src.models.fit import fit
    from src.models.tables import feature_list
    p = parts(t, split)
    models = {m: fit(p['train'], p['validation'], feature_list(m, sel['time']), 'd_sbp', sel['family'], cfg['seed'], R['d_sbp']['params'][m])[0] for m in ['M2', 'M4']}
    f, ax = plt.subplots(2, 3, figsize=(12, 6))
    for row, s in enumerate(src):
        order = mae[mae.source == s].M4.sort_values()
        for col, q in enumerate([0.25, 0.5, 0.75]):
            u = order.index[int(q * (len(order) - 1))]
            g = p['test'][p['test'].uid == u].sort_values('t')
            ax[row, col].plot(g.t, g.d_sbp, 'k.', ms=3, label='observed')
            for m in ['M2', 'M4']:
                ax[row, col].plot(g.t, models[m].predict(g[feature_list(m, sel['time'])]), lw=1, label=m)
            ax[row, col].set_title('%s, P%d of M4 error' % (s, int(q * 100)))
            ax[row, col].set_xlabel('minutes after calibration')
    ax[0, 0].set_ylabel('delta SBP (mmHg)')
    ax[0, 0].legend()
    save('representative_participants.png')

    # documents
    el = info[info.n_segments > 1]
    doc('chronology_audit.md', '# Chronology audit\n\nSubjects processed: %d. Multi-segment subjects: %d. Cases failing a time check: %d (in %d subjects).\n\n' % (len(info), len(el), int(info.chron_failed_cases.sum()), int((info.chron_failed_cases > 0).sum()))
        + 'Checks per case: finite and strictly increasing start times, no overlap between 10 s segments, window sequence numbers in the same order. Only the case list actually visited per subject (longest first, until one was eligible) was checked.\n\n'
        + 'Times are seconds from the start of the source record (125 Hz spacing within segments). No external check against the original VitalDB or MIMIC-III clocks was made.\n\n' + md_table(ex))
    d1, d2 = (lab.sbp - lab.sbp_derived).abs(), (lab.dbp - lab.dbp_derived).abs()
    doc('label_validation.md', '# BP label validation\n\nFormula: SBP = mean of ABP_Raw at ABP_SPeaks; DBP = mean of ABP_Raw at ABP_Turns (1-based indices).\n\nSample: up to 3 evaluation segments per eligible subject, %d segments. Maximum absolute difference SBP %.2g mmHg, DBP %.2g mmHg. Segments differing by more than 0.01 mmHg: %d.\n\nThis verifies the released aggregation, not beat-detection correctness. Implausible segments are listed in the exclusion log.\n' % (len(lab), d1.max(), d2.max(), int(((d1 > .01) | (d2 > .01)).sum())))
    doc('data_audit.md', '# Data audit\n\n' + md_table(elig) + '\n## Exclusions\n\n' + md_table(ex) + '\n## Cohort medians\n\n' + md_table(stats)
        + '\nPPG_F and PPG_Raw are rescaled to 0-1 within every segment in the audited files, so absolute amplitude features were not used.\n')
    print(md_table(elig), md_table(ex), md_table(stats), stab.round(3).to_string(), sep='\n')


if __name__ == '__main__':
    main(sys.argv[1])
