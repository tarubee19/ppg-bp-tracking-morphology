"""Chronology, plausibility and deterministic calibration/evaluation selection."""
import numpy as np

SEG_S = 10.0


def plausible(sbp, dbp, lim):
    sbp, dbp = np.asarray(sbp, float), np.asarray(dbp, float)
    return (np.isfinite(sbp) & np.isfinite(dbp)
            & (sbp >= lim['sbp'][0]) & (sbp <= lim['sbp'][1])
            & (dbp >= lim['dbp'][0]) & (dbp <= lim['dbp'][1])
            & (sbp - dbp >= lim['pp_min']))


def chronology_problem(t0, winseq):
    """t0, winseq in stored order. Returns '' if stored order is a valid time order."""
    d = np.diff(np.asarray(t0, float))
    if not np.all(np.isfinite(t0)):
        return 'non_finite_time'
    if np.any(d <= 0):
        return 'non_monotonic_time'
    if np.any(d < SEG_S - 0.02):
        return 'overlapping_segments'
    if np.any(np.diff(np.asarray(winseq, float)) <= 0):
        return 'window_sequence_disagrees'
    return ''


def spread(idx, n):
    """At most n indices, evenly spread over the whole list."""
    idx = np.asarray(idx)
    if len(idx) <= n:
        return idx
    return idx[np.unique(np.round(np.linspace(0, len(idx) - 1, n)).astype(int))]


def eval_candidates(t0, ok, last_cal_t0, gap_min):
    return np.where(ok & (np.asarray(t0) >= last_cal_t0 + SEG_S + gap_min * 60 - 0.02))[0]
