"""Participant-level inference. Unit of resampling is the participant, never the segment."""
import numpy as np


def bootstrap_ci(x, n_boot, seed, level=0.95):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    means = np.concatenate([x[rng.integers(0, len(x), (500, len(x)))].mean(1) for _ in range(n_boot // 500)])
    return tuple(float(v) for v in np.quantile(means, [(1 - level) / 2, 1 - (1 - level) / 2]))


def signflip_p(x, n, seed):
    """Two-sided sign-flip test of mean paired difference = 0."""
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    obs, hits = abs(x.mean()), 0
    for _ in range(n // 500):
        s = rng.integers(0, 2, (500, len(x))) * 2 - 1
        hits += int((np.abs((s * x).mean(1)) >= obs - 1e-12).sum())
    return (hits + 1) / (500 * (n // 500) + 1)


def holm(ps):
    order = np.argsort(ps)
    adj, running = np.empty(len(ps)), 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(ps) - rank) * ps[i])
        adj[i] = min(1.0, running)
    return adj.tolist()


def summarize(diff, cfg):
    d = np.asarray(diff, float)
    lo, hi = bootstrap_ci(d, cfg['n_boot'], cfg['seed'])
    trimmed = np.sort(d)[int(np.ceil(0.05 * len(d))):]
    return dict(n=len(d), mean=float(d.mean()), median=float(np.median(d)), ci_low=lo, ci_high=hi,
                improved_fraction=float((d < 0).mean()), mean_without_best5pct=float(trimmed.mean()),
                p_signflip=signflip_p(d, cfg['n_boot'], cfg['seed']))


def verdict(by_source, gain):
    s = list(by_source.values())
    supported = all(v['ci_high'] < 0 for v in s)
    broad = all(v['mean_without_best5pct'] < 0 and v['improved_fraction'] > 0.5 for v in s)
    if supported and all(v['mean'] <= -gain for v in s) and broad:
        return 'practically supportive'
    if supported:
        return 'statistically supported but practical criterion not met'
    if any(v['ci_high'] < 0 for v in s):
        return 'improvement supported in one source only: primary criterion not met'
    return 'null result'
