"""Cohort selection and frozen participant split. Uses eligibility and age only, never model outcomes."""
import glob
import json
import os
import random
import sys
import pandas as pd
from src.data.cohort import SOURCES, source_order


def load_shards(root, kind):
    paths = sorted(glob.glob(os.path.join(root, 'data/processed/*/shard_*_' + kind)))
    reader = pd.read_parquet if kind.endswith('parquet') else pd.read_csv
    return pd.concat([reader(p) for p in paths], ignore_index=True)


def assign(selected, prior, cfg, source_index):
    """selected: ordered uids of one source. Prior-exposed uids can never be test."""
    rng = random.Random(cfg['seed'] + 1 + source_index)
    free = [u for u in selected if u not in prior]
    rng.shuffle(free)
    n_test = round(cfg['split'][2] * len(selected))
    n_val = round(cfg['split'][1] * len(selected))
    out = {u: 'test' for u in free[:n_test]}
    out.update({u: 'validation' for u in free[n_test:n_test + n_val]})
    out.update({u: 'train' for u in selected if u not in out})
    return out


def main(root, raw, cfg):
    info = load_shards(root, 'info.csv')
    rows = load_shards(root, 'rows.parquet')
    excl = load_shards(root, 'excl.csv')
    prior = set(pd.read_csv(os.path.join(root, 'splits/prior_exposure_ids.csv')).uid)
    assert len(prior) == 50, 'prior exposure list must hold the 50 recovered IDs'
    info = info.set_index('uid')
    split, selected = {}, {}
    for s_i, source in enumerate(SOURCES):
        order = [source + '_' + os.path.basename(p)[:-4] for p in source_order(raw, source, cfg['seed'])]
        elig = [u for u in order if u in info.index and info.eligible[u] and info.age[u] >= cfg['adult_age']]
        selected[source] = elig[:cfg['n_per_source']]
        split.update(assign(selected[source], prior, cfg, s_i))
        n_test = sum(split[u] == 'test' for u in selected[source])
        print(source, 'processed', sum(info.source == source), 'adult eligible', len(elig), 'selected', len(selected[source]), 'test', n_test)
        if n_test < cfg['min_test_per_source']:
            raise SystemExit('GATE FAILED: fewer than %d test participants in %s' % (cfg['min_test_per_source'], source))
    minors = info[info.eligible & (info.age < cfg['adult_age'])]
    minor_split = {}
    for s_i, source in enumerate(SOURCES):
        minor_split.update(assign(sorted(minors[minors.source == source].index), prior, cfg, 10 + s_i))
    sp = lambda n: os.path.join(root, 'splits', n)
    for name in ['train', 'validation', 'test']:
        pd.DataFrame({'uid': [u for u, v in split.items() if v == name]}).to_csv(sp(name + '_ids.csv'), index=False)
    pd.DataFrame({'uid': list(minor_split), 'split': list(minor_split.values())}).to_csv(sp('minor_sensitivity_ids.csv'), index=False)
    uids = list(split)
    info.loc[uids, ['source', 'file_id', 'age', 'case', 'n_cases', 'n_segments', 'n_eval', 'chron_failed_cases']].assign(
        split=[split[u] for u in uids], prior_exposed=[u in prior for u in uids]).to_csv(sp('participant_case_selection.csv'))
    rows[rows.uid.isin(split)][['uid', 'seg', 't0', 'cal_rank', 'ev0', 'ev5', 'ev10']].to_csv(sp('calibration_eval_indices.csv'), index=False)
    md = os.path.join(root, 'data/metadata')
    info.reset_index().to_csv(os.path.join(md, 'dataset_inventory.csv'), index=False)
    part = info[~info.eligible].reset_index()[['uid', 'source', 'reason']].assign(case='', seg=-1)
    pd.concat([excl, part]).to_csv(os.path.join(md, 'exclusion_log.csv'), index=False)

    # split audit
    tr, va, te = [set(u for u, v in split.items() if v == n) for n in ['train', 'validation', 'test']]
    r = rows[rows.uid.isin(split)]
    last_cal = r[r.cal_rank == cfg['k_primary']].set_index('uid').t0
    first_eval = r[r.ev5].groupby('uid').t0.min()
    checks = {
        'no_subject_overlap': not (tr & va or tr & te or va & te),
        'prior_50_not_in_test': not (prior & te),
        'calibration_eval_disjoint': not bool((r.cal_rank.between(1, cfg['k_primary']) & (r.ev0 | r.ev5 | r.ev10)).any()),
        'evaluation_after_5min_gap': bool((first_eval - last_cal.loc[first_eval.index] >= 310 - 0.05).all()),
        'all_adults': bool((info.loc[uids].age >= cfg['adult_age']).all()),
        'every_participant_has_3_calibration': len(last_cal) == len(split),
    }
    counts = pd.Series({u: split[u] for u in uids}).groupby([info.loc[uids].source.values, pd.Series(split)[uids].values]).size()
    counts.to_csv(os.path.join(root, 'results/tables/split_counts.csv'))
    json.dump(dict(checks=checks, prior_in_selection=len(prior & set(split))), open(os.path.join(root, 'results/tables/split_audit.json'), 'w'), indent=1)
    print(counts.to_string())
    print(checks, 'prior in selection', len(prior & set(split)))
    assert all(checks.values()), checks


if __name__ == '__main__':
    root = sys.argv[1]
    main(root, sys.argv[2], json.load(open(os.path.join(root, 'configs/primary.json'))))
