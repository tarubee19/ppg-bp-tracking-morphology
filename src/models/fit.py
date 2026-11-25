"""Small fixed model search. Fit on training participants, choose on validation participants."""
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

GRID = {'ridge': [dict(alpha=a) for a in (0.1, 1, 10, 100, 1000, 10000)],
        'hgb': [dict(max_iter=i, max_leaf_nodes=l) for i in (100, 300) for l in (7, 31)]}


def make(family, params, seed):
    if family == 'ridge':
        est = Ridge(**params)
    else:
        est = HistGradientBoostingRegressor(loss='absolute_error', learning_rate=0.05, min_samples_leaf=200,
                                            early_stopping=False, random_state=seed, **params)
    return Pipeline([('impute', SimpleImputer(strategy='median')), ('scale', StandardScaler()), ('model', est)])


def weights(uid):
    """Every participant carries equal total weight."""
    n = uid.map(uid.value_counts())
    return (1.0 / n).to_numpy() * len(uid) / uid.nunique()


def participant_mae(table, pred, target):
    return (table[target] - pred).abs().groupby(table.uid).mean()


def fit(train, val, features, target, family, seed, params=None):
    best = None
    for p in ([params] if params else GRID[family]):
        m = make(family, p, seed)
        m.fit(train[features], train[target], model__sample_weight=weights(train.uid))
        score = float(participant_mae(val, m.predict(val[features]), target).mean())
        if best is None or score < best[2]:
            best = (m, p, score)
    return best
