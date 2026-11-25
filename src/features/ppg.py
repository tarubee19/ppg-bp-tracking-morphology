"""Amplitude-free PPG features. PPG is rescaled 0-1 per segment in PulseDB, so no amplitude features."""
import numpy as np

FS = 125
MORPH = ['rise_s', 'fall_s', 'peak_pos', 'w25_s', 'w50_s', 'w75_s', 'w50_frac', 'sys_area', 'dia_area',
         'area_ratio', 'up_slope', 'down_slope', 'skew', 'kurt']


def to_index(a, n):
    """MATLAB 1-based positions -> sorted unique 0-based indices."""
    a = np.asarray(a, float).ravel()
    a = a[np.isfinite(a)].astype(int) - 1
    return np.unique(a[(a >= 0) & (a < n)])


def heart_rate(peaks, fs=FS):
    d = np.diff(peaks) / fs
    d = d[(d >= 60 / 220) & (d <= 2.0)]
    return float(60 / np.median(d)) if len(d) >= 3 else np.nan


def beat_features(x, a, b, p, fs=FS):
    y = x[a:b + 1].astype(float)
    y = y - np.linspace(y[0], y[-1], len(y))
    h = y[p - a]
    if not h > 1e-6:
        return None
    y = y / h
    k = p - a
    dur = (b - a) / fs
    w = [float(np.sum(y >= q)) / fs for q in (0.25, 0.5, 0.75)]
    sys_area = float(np.sum(y[:k + 1])) / fs
    dia_area = float(np.sum(y[k + 1:])) / fs
    if sys_area <= 0:
        return None
    d = np.diff(y) * fs
    z = (y - y.mean()) / (y.std() + 1e-12)
    return [k / fs, dur - k / fs, k / (b - a), w[0], w[1], w[2], w[1] / dur, sys_area, dia_area,
            dia_area / sys_area, float(d.max()), float(d.min()), float(np.mean(z ** 3)), float(np.mean(z ** 4))]


def morphology(x, peaks, onsets, fs=FS):
    """Median of per-beat features; None if fewer than 3 valid beats."""
    x = np.asarray(x, float).ravel()
    if not np.all(np.isfinite(x)):
        return None
    out = []
    for a, b in zip(onsets[:-1], onsets[1:]):
        if not 0.3 <= (b - a) / fs <= 2.0:
            continue
        pk = peaks[(peaks > a) & (peaks < b)]
        if len(pk) != 1:
            continue
        f = beat_features(x, a, b, pk[0], fs)
        if f is not None:
            out.append(f)
    if len(out) < 3:
        return None
    return dict(zip(MORPH, np.median(np.array(out), axis=0).tolist()))
