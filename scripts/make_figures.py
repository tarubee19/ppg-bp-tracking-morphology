"""Regenerate every figure in figures/ from the saved aggregate results.

No numbers are typed into this script: everything is read from results/.
Usage:  python scripts/make_figures.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'figures'
R = json.loads((ROOT / 'results/tables/results.json').read_text())

SOURCES = ['MIMIC', 'Vital']
NAME = {'MIMIC': 'MIMIC', 'Vital': 'VitalDB'}
COLOR = {'MIMIC': '#2a78d6', 'Vital': '#eb6834'}
MARK = {'MIMIC': 'o', 'Vital': 's'}
BASE, MORPH, INK, GRID = '#a9a8a2', '#2a78d6', '#1f1f1e', '#e4e3dd'
GAIN = 'MAE reduction from adding morphology (mmHg)'

plt.rcParams.update({
    'figure.facecolor': 'white', 'axes.facecolor': 'white', 'savefig.facecolor': 'white',
    'font.size': 10, 'text.color': INK, 'axes.labelcolor': INK, 'xtick.color': INK, 'ytick.color': INK,
    'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#c3c2b7',
    'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.8, 'axes.axisbelow': True,
    'legend.frameon': False, 'axes.titlesize': 11, 'axes.titleweight': 'bold',
})


def save(fig, folder, name):
    d = OUT / folder
    d.mkdir(parents=True, exist_ok=True)
    fig.savefig(d / name, dpi=160, bbox_inches='tight', metadata={'Software': None})
    plt.close(fig)


def gain(v):
    """Stored differences are M4 minus M2 (negative favours morphology); flip to a gain."""
    return -v['mean'], -v['ci_high'], -v['ci_low']


def paired_mae(target, folder, name, title):
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    x = np.arange(len(SOURCES))
    for off, model, label, colour in [(-0.2, 'M2', 'Calibration BP + time + HR (M2)', BASE),
                                      (0.2, 'M4', '+ PPG morphology (M4)', MORPH)]:
        vals = [R[target]['table'][s][model]['mean'] for s in SOURCES]
        bars = ax.bar(x + off, vals, 0.38, label=label, color=colour)
        ax.bar_label(bars, fmt='%.2f', padding=2)
    ax.set_xticks(x, [NAME[s] for s in SOURCES])
    ax.set_ylabel('Participant-level MAE (mmHg)\nlower is better')
    ax.set_title(title, loc='left', pad=34)
    ax.legend(loc='lower left', bbox_to_anchor=(0, 1.0), ncol=2)
    ax.grid(axis='x', visible=False)
    ax.margins(y=0.12)
    save(fig, folder, name)


def forest(rows, folder, name, title, note=None):
    """rows: list of (label, {source: stats})."""
    fig, ax = plt.subplots(figsize=(7.4, 1.6 + 0.46 * len(rows)))
    for i, (_, by) in enumerate(rows):
        for off, s in zip((-0.16, 0.16), SOURCES):
            g, lo, hi = gain(by[s])
            ax.errorbar(g, i + off, xerr=[[g - lo], [hi - g]], fmt=MARK[s], color=COLOR[s], capsize=3, ms=6, lw=1.6,
                        label=NAME[s] if i == 0 else None)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.axvline(0, color=INK, lw=1)
    ax.axvline(1, color=INK, lw=1, ls='--')
    ax.set_xlim(left=min(-0.1, ax.get_xlim()[0]))
    ax.set_xlabel(GAIN + '\nhigher favours morphology; bars are 95% participant bootstrap CIs' + ('\n' + note if note else ''))
    ax.set_title(title, loc='left', pad=30)
    ax.legend(loc='lower left', bbox_to_anchor=(0, 1.0), ncol=2)
    ax.grid(axis='y', visible=False)
    save(fig, folder, name)


def main():
    note = 'Dashed line: prespecified 1 mmHg project criterion (SBP only; not a clinical threshold).'
    paired_mae('d_sbp', 'results', 'sbp_mae_comparison.png', 'SBP-change error, test participants')
    paired_mae('d_dbp', 'results', 'dbp_mae_comparison.png', 'DBP-change error, test participants (secondary)')
    forest([('SBP (primary)', R['d_sbp']['M4_vs_M2'])], 'results', 'gain_with_ci.png',
           'Added value of morphology (M4 vs M2)', note)
    forest([('SBP (primary)', R['d_sbp']['M4_vs_M2']), ('DBP (secondary)', R['d_dbp']['M4_vs_M2'])],
           'results', 'sbp_dbp_gain.png', 'SBP and DBP', note)

    # participant-level distribution (binned counts only)
    h = pd.read_csv(ROOT / 'results/metrics/gain_histogram.csv')
    h = h[h.target == 'SBP']
    fig, axes = plt.subplots(2, 1, figsize=(6.8, 4.8), sharex=True, sharey=True)
    for ax, s in zip(axes, SOURCES):
        g = h[h.source == s].reset_index(drop=True)
        lo = g.gain_bin_low.replace(-np.inf, g.gain_bin_low[np.isfinite(g.gain_bin_low)].min() - 0.5)
        ax.bar(lo, g.participants, width=0.46, align='edge', color=COLOR[s])
        ax.axvline(0, color=INK, lw=1)
        frac = R['d_sbp']['M4_vs_M2'][s]['improved_fraction']
        ax.set_title('%s: %.0f%% of participants improved' % (NAME[s], 100 * frac), loc='left')
        ax.set_ylabel('Participants')
    axes[1].set_xlabel('Per-participant SBP MAE reduction (mmHg); end bins are open-ended')
    fig.tight_layout()
    save(fig, 'results', 'participant_gain_distribution.png')

    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    pct = [100 * R['d_sbp']['M4_vs_M2'][s]['improved_fraction'] for s in SOURCES]
    bars = ax.bar([NAME[s] for s in SOURCES], pct, 0.5, color=[COLOR[s] for s in SOURCES])
    ax.bar_label(bars, fmt='%.0f%%', padding=2)
    ax.axhline(50, color=INK, lw=1, ls='--')
    ax.set_ylim(0, 100)
    ax.set_ylabel('Participants with lower SBP MAE\nwith morphology (%)')
    ax.set_title('Share of participants improved', loc='left')
    ax.grid(axis='x', visible=False)
    save(fig, 'results', 'percent_improved.png')

    S = R['sensitivity']
    primary = R['d_sbp']['M4_vs_M2']
    forest([('Primary', primary), ('Ridge regression', S['other_family']), ('Stricter BP limits', S['strict_bp_limits']),
            ('ECG heart rate', S['ecg_hr']), ('Raw PPG morphology', S['raw_ppg_morphology']),
            ('Timing features only', S['timing_features_only']), ('Shape features only', S['shape_features_only']),
            ('All ages', S['all_ages'])],
           'robustness', 'sensitivity_analyses.png', 'Sensitivity analyses (SBP)', note)
    forest([('0 min', S['gap0']), ('5 min (primary)', primary), ('10 min', S['gap10'])],
           'robustness', 'calibration_gap.png', 'Gap between calibration and evaluation (SBP)', note)

    B = R['calibration_budget']
    ks = sorted(B, key=int)
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    for off, s in zip((-0.06, 0.06), SOURCES):
        v = [gain(B[k][s]['M4_minus_M2']) for k in ks]
        g, lo, hi = (np.array(a) for a in zip(*v))
        ax.errorbar(np.arange(len(ks)) + off, g, yerr=[g - lo, hi - g], fmt=MARK[s] + '-', color=COLOR[s], capsize=3, lw=2, ms=7, label=NAME[s])
    ax.axhline(1, color=INK, lw=1, ls='--')
    ax.set_xticks(range(len(ks)), ks)
    ax.set_ylim(0, None)
    ax.set_xlabel('Calibration segments (common evaluation window, 286 participants per source)')
    ax.set_ylabel(GAIN.replace(' from', '\nfrom'))
    ax.set_title('Calibration budget (SBP)', loc='left', pad=30)
    ax.legend(loc='lower left', bbox_to_anchor=(0, 1.0), ncol=2)
    save(fig, 'robustness', 'calibration_budget.png')

    L = R['large_change']
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.6))
    x = np.arange(len(SOURCES))
    for ax, key, ylabel, fmt, scale in [(axes[0], 'mae', 'MAE (mmHg), lower is better', '%.1f', 1),
                                        (axes[1], 'direction_accuracy', 'Correct direction (%), higher is better', '%.0f', 100)]:
        for off, m, c, lab in [(-0.2, 'M2', BASE, 'M2'), (0.2, 'M4', MORPH, 'M4 (+ morphology)')]:
            bars = ax.bar(x + off, [scale * L[s][m][key] for s in SOURCES], 0.38, color=c, label=lab)
            ax.bar_label(bars, fmt=fmt, padding=2)
        ax.set_xticks(x, [NAME[s] for s in SOURCES])
        ax.set_ylabel(ylabel)
        ax.grid(axis='x', visible=False)
        ax.margins(y=0.12)
    axes[0].legend(loc='lower left', bbox_to_anchor=(0, 1.0), ncol=2)
    fig.suptitle('Segments with SBP change of 10 mmHg or more', x=0.01, ha='left', fontweight='bold')
    fig.tight_layout()
    save(fig, 'robustness', 'large_change.png')

    C = R['cross_source']
    cross = {'MIMIC': C['Vital_to_MIMIC']['M4_minus_M2'], 'Vital': C['MIMIC_to_Vital']['M4_minus_M2']}
    within = R['d_sbp']['M4_vs_M2']
    forest([('Pooled training (primary)', within), ('Trained on the other source only', cross)],
           'robustness', 'cross_source.png', 'Transfer across sources (SBP), by test source', note)
    print('figures written to', OUT)


if __name__ == '__main__':
    main()
