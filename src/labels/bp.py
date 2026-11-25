"""Label re-derivation: PulseDB SegSBP/SegDBP = mean ABP at systolic peaks / turning points."""
import numpy as np
from src.features.ppg import to_index


def derive_bp(abp, speaks, turns):
    abp = np.asarray(abp, float).ravel()
    s, d = to_index(speaks, len(abp)), to_index(turns, len(abp))
    return (float(abp[s].mean()) if len(s) else np.nan, float(abp[d].mean()) if len(d) else np.nan)


def delta(values, calibration_values):
    return np.asarray(values, float) - float(np.mean(calibration_values))
