import json, math
import numpy as np
from scipy.optimize import minimize
R = json.load(open('sand_final5.json')); sets = json.load(open('lone_sets.json'))
solo = {l: r for l, n, r in json.load(open('play_runs.json'))['solo'] if len(n) == 1 and l == n[0]}
for n, r in json.load(open('lone_border.json')).items(): solo[n] = r
NS = {n: (3000 if n in json.load(open('lone_border.json')) else 800) for n in solo}
keep = sets['keep']; idx = {n: i for i, n in enumerate(keep)}
groups = json.load(open('lone_groups_res.json'))
coord = lambda n: R[n]['IN'] >= 2 and R[n]['CH'] >= 4
def kind(names):
    c = [coord(n) for n in names]
    if not any(c): return 'herd'
    if all(c) and len(set(names)) == 1: return 'pack'
    return 'mixed'
KINDS = ['herd', 'pack', 'mixed']
obs = [([n], solo[n]['win'], NS[n]) for n in keep] + [(names, r['win'], 600) for _, names, r in groups]
def unpack(x, with_g):
    beta = math.exp(x[0]); S = np.exp(x[1:1 + len(keep)])
    g = dict(zip(KINDS, x[1 + len(keep):])) if with_g else dict.fromkeys(KINDS, 0.0)
    return beta, S, g
def predict(names, beta, S, g):
    B = sum(S[idx[n]] for n in names) * math.exp(g[kind(names)] * (len(names) - 1))
    return 1 / (1 + B ** beta), B
def nll(x, with_g):
    beta, S, g = unpack(x, with_g); L = 0
    for names, p, N in obs:
        q, _ = predict(names, beta, S, g); q = min(max(q, 1e-6), 1 - 1e-6)
        L -= N * (p * math.log(q) + (1 - p) * math.log(1 - q))
    return L
out = {}
for with_g in (False, True):
    x0 = np.zeros(1 + len(keep) + (3 if with_g else 0))
    b = [(-2, 2)] + [(-4, 4)] * len(keep) + ([(-1.5, 1.5)] * 3 if with_g else [])
    r = minimize(nll, x0, args=(with_g,), method='L-BFGS-B', bounds=b)
    beta, S, g = unpack(r.x, with_g)
    res = [(predict(names, beta, S, g)[0] - p) for names, p, N in obs if len(names) > 1]
    out['g' if with_g else 'plain'] = dict(beta=beta, S={n: float(S[idx[n]]) for n in keep}, gamma=g,
        rmse_groups=math.sqrt(np.mean(np.square(res))), maxerr=max(abs(e) for e in res),
        groups=[dict(label=l, names=names, kind=kind(names), sim=rr['win'], pred=predict(names, beta, S, g)[0], B=predict(names, beta, S, g)[1], down=rr['down'], death=rr['death'], fled=rr['fled'], inj=rr['inj'], rounds=rr['rounds']) for l, names, rr in groups])
    print('with group factor' if with_g else 'plain sum', 'beta', round(beta, 2), 'gamma', {k: round(v, 2) for k, v in g.items()}, 'rmse', round(out['g' if with_g else 'plain']['rmse_groups'], 3), 'max', round(out['g' if with_g else 'plain']['maxerr'], 2))
json.dump(out, open('lone_fit.json', 'w'), indent=1)
o = out['g']
for gr in sorted(o['groups'], key=lambda x: x['B']):
    print(f"{gr['label'][:48]:48} {gr['kind']:5} B {gr['B']:.2f} pred {gr['pred']:.2f} sim {gr['sim']:.2f}  plain {[x for x in out['plain']['groups'] if x['label']==gr['label']][0]['pred']:.2f}")
for n in sorted(o['S'], key=o['S'].get): print(f"{o['S'][n]:6.2f} {solo[n]['win']:.3f} {R[n]['tier']:8} {n}")
