"""5-fold cross-validation by creature for rating variants (offline, stored win rates)."""
import json, random, statistics, math
import numpy as np
import cer_v4 as V
import gurps_sim3 as S
from gurps_sim import p_success
from gurps_sim2 import p_crit_fail

rows = json.load(open('refit_rows.json'))                 # has x4, xn (=v4.1), n_cer, n_hot
import os
K50 = json.load(open('k50_measured.json')) if os.path.exists('k50_measured.json') else {}
for r in rows:
    k50 = K50.get(r['name']) or 200.0
    r['xm'] = math.log(k50 / r['k'])
rng = random.Random(9); cs = [V.gen_creature(rng, i) for i in range(70)]; cm = {c.name: c for c in cs}

def fumble(c):
    """Chance the monster's typical attack critically fails, with its expected shock."""
    pc = V.REF_PARTY[0]
    a = S.C3(c, 1, 0); d = S.C3(pc, 0, 0)
    loc, da, _ = S.strike_ev(c, pc, a.base_skill(d), d.defense_value(a)[1])
    net = c.skill + S.PEN[loc] - 2 * da
    return statistics.mean(p_crit_fail(net - s) for s in (0, 2, 4))
for r in rows:
    c = cm[r['name']]
    r['q'] = (1 - p_success(c.cowardice)) if c.cowardice else 0.0
    r['fum'] = fumble(c)
    r['reflex'] = 1.0 if S.policy(c)['chooser'] == 'reflex' else 0.0

def fit(X, y, iters=4000, lr=0.3, l2=1e-3):
    X = np.column_stack([np.ones(len(X)), X]); y = np.array(y); w = np.zeros(X.shape[1]); w[1] = 1.0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        w -= lr * (X.T @ (p - y) / len(y) + l2 * np.r_[0, w[1:]])
    return w
def pred(w, X):
    X = np.column_stack([np.ones(len(X)), X]); return 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))

variants = {
    'additive CER':                lambda r: [r['n_cer']],
    'v4':                          lambda r: [r['x4']],
    'v4.1 (structural fixes)':     lambda r: [r['xn']],
    'v4.1 + cowardice slope':      lambda r: [r['xn'], r['q'] * r['xn']],
    'v4.1 + cowardice + fumble':   lambda r: [r['xn'], r['q'] * r['xn'], r['fum']],
    'v4.1 + cow + fumble + reflex':lambda r: [r['xn'], r['q'] * r['xn'], r['fum'], r['reflex']],
    'v4.2 (+ morale fix)':         lambda r: [r['x42']],
    'v4.3 (+ swarm-aware PCs)':    lambda r: [r['x43']],
    'v4.4 (+ knockouts)':          lambda r: [r['x44']],
    'measured 50% band size':      lambda r: [r['xm']],
    'v4.4 calibrated by 1 sim':    lambda r: [r['x44'], r['xm']],
    'measured + cowardice slope':  lambda r: [r['xm'], r['q'] * r['xm']],
}
names = sorted(cm); random.Random(1).shuffle(names)
folds = [set(names[i::5]) for i in range(5)]
print(f"{'variant':32s} {'CV MAE':>7s} {'RMSE':>6s} {'within10':>9s}   bias: IN0-3  IN4-5  person  SC6/9   skill<=10")
for label, f in variants.items():
    errs = []; res = []
    for k in range(5):
        tr = [r for r in rows if r['name'] not in folds[k]]; te = [r for r in rows if r['name'] in folds[k]]
        w = fit([f(r) for r in tr], [r['win'] for r in tr])
        p = pred(w, [f(r) for r in te])
        for r, pp in zip(te, p): res.append((r, pp - r['win']))
    e = [x for _, x in res]
    def b(sel): v = [x for r, x in res if sel(cm[r['name']])]; return statistics.mean(v)
    print(f"{label:32s} {statistics.mean(map(abs, e)):7.3f} {math.sqrt(statistics.mean(x*x for x in e)):6.3f} "
          f"{sum(abs(x) <= .1 for x in e)/len(e):8.0%}   "
          f"{b(lambda c: c.IN <= 3):+6.3f} {b(lambda c: 4 <= c.IN <= 5):+6.3f} {b(lambda c: c.IN >= 6):+6.3f} "
          f"{b(lambda c: c.cowardice in (6, 9)):+6.3f} {b(lambda c: c.skill <= 10):+8.3f}")

# final link for the measured rating on all data
w = fit([[r['xm'], r['q'] * r['xm']] for r in rows], [r['win'] for r in rows])
print(f"\nfinal link (all data): P(win) = logistic({w[0]:+.2f} + ({w[1]:.2f} + {w[2]:.2f} q) * ln(k50/k))")
