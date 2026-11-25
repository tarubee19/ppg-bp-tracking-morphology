import json
import os
import h5py
import numpy as np
import pandas as pd
import pytest
from src.features.ppg import to_index, heart_rate, morphology, MORPH
from src.calibration.select import plausible, chronology_problem, spread, eval_candidates
from src.calibration.splits import assign
from src.labels.bp import derive_bp, delta
from src.data.extract import process
from src.models.tables import build, feature_list
from src.models.fit import fit
from src.statistics.participant import summarize, holm

CFG = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'configs', 'primary.json')))


def pulse(period=100, n=1250):
    ph = (np.arange(n) % period) / period
    x = np.where(ph < 0.25, np.sin(ph / 0.25 * np.pi / 2), np.cos((ph - 0.25) / 0.75 * np.pi / 2))
    onsets = np.arange(1, n, period, dtype=float)
    return x, onsets + period // 4, onsets


def write_subject(path, n=60, case='c1', age=50.0):
    x, pk, on = pulse()
    with h5py.File(path, 'w') as f:
        store = f.create_group('refs')
        g = f.create_group('Subj_Wins')
        vals = dict(T=[540 + 10 * i + np.arange(1250) * 0.008 for i in range(n)], SegSBP=[[120.0 + i % 7] for i in range(n)],
                    SegDBP=[[70.0 + i % 5] for i in range(n)], CaseID=[np.array([ord(c) for c in case], np.uint16)] * n,
                    WinSeqID=[[i + 1.0] for i in range(n)], Age=[[age]] * n, PPG_F=[x] * n, PPG_Raw=[x] * n,
                    PPG_SPeaks=[pk] * n, PPG_Turns=[on] * n, ECG_RPeaks=[pk] * n, ABP_Raw=[70 + 50 * x] * n,
                    ABP_SPeaks=[pk] * n, ABP_Turns=[on] * n)
        for k, v in vals.items():
            refs = [store.create_dataset('%s_%d' % (k, i), data=np.asarray(a)).ref for i, a in enumerate(v)]
            g.create_dataset(k, data=np.array(refs, dtype=h5py.ref_dtype).reshape(1, -1), dtype=h5py.ref_dtype)


def test_loading_and_calibration_separation(tmp_path):
    p = str(tmp_path / 'p000001.mat')
    write_subject(p)
    info, rows, excl, labels = process('Vital', p, CFG)
    assert info['eligible'] and info['case'] == 'c1' and info['n_segments'] == 60
    r = pd.DataFrame(rows)
    cal = r[r.cal_rank.between(1, 3)]
    assert list(cal.seg) == [0, 1, 2]
    assert not (cal.ev0 | cal.ev5 | cal.ev10).any()
    assert r[r.ev5].t0.min() - cal.t0.max() >= 310 - 1e-6
    assert r[r.ev0].t0.min() - cal.t0.max() >= 10 - 1e-6
    assert all(abs(a - b) < 200 for _, _, _, a, b, _, _ in labels)


def test_single_case_too_short_is_ineligible(tmp_path):
    p = str(tmp_path / 'p000002.mat')
    write_subject(p, n=40)
    assert not process('Vital', p, CFG)[0]['eligible']


def test_time_and_chronology():
    assert chronology_problem([540, 550, 600], [1, 2, 7]) == ''
    assert chronology_problem([540, 530], [1, 2]) == 'non_monotonic_time'
    assert chronology_problem([540, 545], [1, 2]) == 'overlapping_segments'
    assert chronology_problem([540, 550], [2, 1]) == 'window_sequence_disagrees'
    assert list(eval_candidates([0, 310, 320], np.array([True] * 3), 0, 5)) == [1, 2]


def test_labels_and_delta():
    assert derive_bp([0, 120, 80, 130, 70], [2, 4], [3, 5]) == (125.0, 75.0)
    assert list(delta([130, 110], [118, 120, 122])) == [10, -10]


def test_plausibility():
    ok = plausible([120, 40, 120, 300], [80, 30, 115, 80], CFG['limits'])
    assert list(ok) == [True, False, False, False]


def test_features_amplitude_free():
    x, pk, on = pulse()
    pk0, on0 = to_index(pk, len(x)), to_index(on, len(x))
    assert abs(heart_rate(pk0) - 75) < 1e-6
    a, b = morphology(x, pk0, on0), morphology(3 * x + 7, pk0, on0)
    assert set(a) == set(MORPH) and all(np.isclose(a[k], b[k]) for k in MORPH)
    assert abs(a['peak_pos'] - 0.25) < 0.02


def test_split_disjoint_and_prior_barred():
    ids = ['u%d' % i for i in range(100)]
    prior = set(ids[:30])
    s = assign(ids, prior, CFG, 0)
    assert len(s) == 100 and sum(v == 'test' for v in s.values()) == 20
    assert all(s[u] != 'test' for u in prior)
    assert assign(ids, prior, CFG, 0) == s
    assert list(spread(np.arange(1000), 200))[0] == 0 and len(spread(np.arange(1000), 200)) == 200


def synthetic_rows(n=40, seed=0, ns=60):
    rng = np.random.default_rng(seed)
    out = []
    for u in range(n):
        for i in range(ns):
            m = {k: rng.normal() for k in MORPH}
            hr = 70 + rng.normal(0, 3)
            out.append(dict(uid='u%d' % u, source='Vital', seg=i, t0=540 + 10 * i + (300 if i >= 3 else 0),
                            sbp=120 + 5 * m['rise_s'] * (i >= 3) + rng.normal(), dbp=70 + rng.normal(),
                            cal_rank=i + 1 if i < 30 else 0, ev0=i >= 3, ev5=i >= 3, ev10=i >= 33,
                            hr=hr, ecg_hr=hr, **m, **{'raw_' + k: v for k, v in m.items()}))
    return pd.DataFrame(out)


def test_table_and_model_recover_signal_without_leakage():
    t = build(synthetic_rows(), CFG)
    cal = synthetic_rows().query('uid == "u0" and cal_rank in [1, 2, 3]')
    assert np.isclose(t[t.uid == 'u0'].base_sbp.iloc[0], cal.sbp.mean())
    assert (t.t > 0).all()
    f4 = feature_list('M4', 'linear')
    assert not {'uid', 'source', 'sbp', 'dbp', 'd_sbp', 'seg', 't0'} & set(f4)
    tr, va = t[t.uid.isin(['u%d' % i for i in range(30)])], t[~t.uid.isin(['u%d' % i for i in range(30)])]
    m2 = fit(tr, va, feature_list('M2', 'linear'), 'd_sbp', 'ridge', 0)[2]
    m4 = fit(tr, va, f4, 'd_sbp', 'ridge', 0)[2]
    assert m4 < m2 - 1
    k10 = build(synthetic_rows(ns=100), CFG, k=1, common_k=30)
    assert k10.t0.min() >= synthetic_rows(ns=100).query('cal_rank == 30').t0.iloc[0] + 310 - 1e-6


def test_statistics():
    r = summarize(np.full(100, -2.0) + np.linspace(-.5, .5, 100), dict(n_boot=2000, seed=1))
    assert r['ci_high'] < 0 and r['improved_fraction'] == 1
    assert holm([0.01, 0.04]) == [0.02, 0.04]
