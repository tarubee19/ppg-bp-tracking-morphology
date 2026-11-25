"""EXPLORATORY ONLY: compact 1D CNN on raw PPG. Cannot replace the preregistered M2 vs M4 comparison."""
import os, sys, json, glob
import numpy as np, pandas as pd, torch, torch.nn as nn
from src.calibration.splits import load_shards
from src.models.tables import build, feature_list
from src.models.fit import fit
from src.evaluation.analysis import load, parts, primary_summary

SCAL = ['base_sbp', 'base_dbp', 't', 't2', 'hr', 'd_hr']


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        def block(i, o, k):
            return nn.Sequential(nn.Conv1d(i, o, k, 2, k // 2), nn.BatchNorm1d(o), nn.ReLU(), nn.MaxPool1d(2))
        self.enc = nn.Sequential(block(1, 32, 15), block(32, 64, 11), block(64, 128, 7), block(128, 128, 5), nn.AdaptiveAvgPool1d(1), nn.Flatten())
        self.head = nn.Sequential(nn.Linear(256 + len(SCAL), 128), nn.ReLU(), nn.Dropout(0.2), nn.Linear(128, 1))

    def forward(self, cur, cal, s):
        n = cur.shape[0]
        z = self.enc(torch.cat([cur, cal.reshape(n * 3, 1, -1)]))
        a, c = z[:n], z[n:].reshape(n, 3, -1).mean(1)
        return self.head(torch.cat([a, a - c, s], 1))[:, 0]


def main(root):
    cfg = json.load(open(os.path.join(root, 'configs/primary.json')))
    R = json.load(open(os.path.join(root, 'results/tables/results.json')))
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    assert dev == 'cuda', 'switch the runtime to T4 first'
    rows, split, _ = load(root)
    table = build(rows, cfg)
    W, index, n = [], {}, 0
    for f in sorted(glob.glob(os.path.join(root, 'data/extras/x_*_waves.npz'))):
        z = np.load(f)
        for u, s in zip(z['uid'], z['seg']):
            index.setdefault((str(u), int(s)), n); n += 1
        W.append(z['ppg'])
    W = torch.from_numpy(np.concatenate(W)).to(dev)
    cal = {}
    r = rows[(rows.cal_rank >= 1) & (rows.cal_rank <= 3)].sort_values(['uid', 'cal_rank'])
    for u, g in r.groupby('uid'):
        ids = [index.get((u, int(s))) for s in g.seg]
        if len(ids) == 3 and None not in ids:
            cal[u] = ids
    table = table.assign(w=[index.get((u, int(s)), -1) for u, s in zip(table.uid, table.seg)])
    sub = table[(table.w >= 0) & table.uid.isin(cal)].reset_index(drop=True)
    P = parts(sub, split)
    mu, sd = P['train'][SCAL].mean(), P['train'][SCAL].std().replace(0, 1)
    ysd = float(P['train'].d_sbp.std())
    print({k: (len(v), v.uid.nunique()) for k, v in P.items()}, flush=True)

    def tensors(d):
        return (torch.tensor(d.w.to_numpy(), device=dev), torch.tensor(np.array([cal[u] for u in d.uid]), device=dev),
                torch.tensor(((d[SCAL] - mu) / sd).fillna(0).to_numpy(np.float32), device=dev),
                torch.tensor((d.d_sbp / ysd).to_numpy(np.float32), device=dev))
    T = {k: tensors(v) for k, v in P.items()}

    def predict(net, k):
        net.eval()
        w, c, s, _ = T[k]
        with torch.no_grad():
            return np.concatenate([net(W[w[i:i + 512]].float()[:, None], W[c[i:i + 512]].float(), s[i:i + 512]).cpu().numpy()
                                   for i in range(0, len(w), 512)]) * ysd

    def pmae(d, pred):
        return (d.d_sbp - pred).abs().groupby(d.uid).mean()

    preds, hist = [], []
    for seed in (cfg['seed'], cfg['seed'] + 1, cfg['seed'] + 2):
        torch.manual_seed(seed)
        net = Net().to(dev)
        opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=1e-4)
        w, c, s, y = T['train']
        best, state, bad = 1e9, None, 0
        for ep in range(30):
            net.train()
            for i in torch.randperm(len(w), device=dev).split(256):
                opt.zero_grad()
                loss = (net(W[w[i]].float()[:, None], W[c[i]].float(), s[i]) - y[i]).abs().mean()
                loss.backward(); opt.step()
            v = float(pmae(P['validation'], predict(net, 'validation')).mean())
            print('seed', seed, 'epoch', ep, 'val MAE %.3f' % v, flush=True)
            if v < best:
                best, state, bad = v, {k: x.clone() for k, x in net.state_dict().items()}, 0
            else:
                bad += 1
            if bad == 5:
                break
        net.load_state_dict(state)
        preds.append(predict(net, 'test'))
        hist.append(dict(seed=seed, best_val_mae=best))

    test = P['test']
    full = parts(build(rows, cfg), split)
    mae = {'M0': pmae(test, 0.0), 'CNN': sum(pmae(test, p) for p in preds) / len(preds)}
    for m in ('M2', 'M4'):
        feats = feature_list(m, R['selection']['time'])
        est = fit(full['train'], full['validation'], feats, 'd_sbp', R['selection']['family'], cfg['seed'], R['d_sbp']['params'][m])[0]
        mae[m] = pmae(test, est.predict(test[feats]))
    mae = pd.DataFrame(mae)
    mae['source'] = test.groupby('uid').source.first()
    mae.to_csv(os.path.join(root, 'results/participant_metrics/cnn_exploratory.csv'))
    res = dict(status='exploratory', note='test segments are the up-to-40 cached per participant', seeds=hist,
               table=mae.groupby('source')[['M0', 'M2', 'M4', 'CNN']].mean().to_dict(),
               CNN_minus_M2=primary_summary(mae, cfg, 'CNN', 'M2'), CNN_minus_M4=primary_summary(mae, cfg, 'CNN', 'M4'))
    json.dump(res, open(os.path.join(root, 'results/tables/cnn_exploratory.json'), 'w'), indent=1, default=float)
    print(res, '\nCNN_DONE', flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
