"""Encounter budget: P(k PCs beat group) = sigmoid(beta * (ln k - ln B)), B = (sum S_i^a)^(1/a)."""
import json, math
import numpy as np
def sig(z):
    z = max(-50.0, min(50.0, z)); return 1 / (1 + math.exp(-z))
from scipy.optimize import minimize
D = json.load(open('play_runs.json'))
N = 300
singles = {}; groups = []
for label, names, pts in D['sweep']:
    data = [(k, r['win']) for k, r in pts]
    if len(names) == 1 and label == names[0]: singles[label] = data
    else: groups.append((label, names, data))
species = sorted(singles)
idx = {n: i for i, n in enumerate(species)}
def nll_single(x):
    beta = math.exp(x[0]); lnS = x[1:]; L = 0
    for n, data in singles.items():
        for k, p in data:
            q = sig(beta * (math.log(k) - lnS[idx[n]]))
            q = min(max(q, 1e-6), 1 - 1e-6); w = p * N
            L -= w * math.log(q) + (N - w) * math.log(1 - q)
    return L
x0 = np.zeros(len(species) + 1)
res = minimize(nll_single, x0, method='L-BFGS-B', bounds=[(-3, 3)] + [(-5, 5)] * len(species))
beta = math.exp(res.x[0]); S = {n: math.exp(res.x[1 + idx[n]]) for n in species}
def pred(names, k, a):
    B = sum(S[x] ** a for x in names) ** (1 / a)
    return sig(beta * (math.log(k) - math.log(B))), B
def nll_group(a):
    L = 0
    for label, names, data in groups:
        for k, p in data:
            q, _ = pred(names, k, a[0]); q = min(max(q, 1e-6), 1 - 1e-6); w = p * N
            L -= w * math.log(q) + (N - w) * math.log(1 - q)
    return L
ra = minimize(nll_group, [1.0], bounds=[(0.2, 3)], method='L-BFGS-B')
alpha = ra.x[0]
def rmse(a):
    e = [(pred(names, k, a)[0] - p) for _, names, data in groups for k, p in data]
    return math.sqrt(sum(x * x for x in e) / len(e))
out = dict(beta=beta, alpha=alpha, S=S, rmse_alpha1=rmse(1.0), rmse_alpha=rmse(alpha),
           singles_rmse=math.sqrt(np.mean([(sig(beta * (math.log(k) - math.log(S[n]))) - p) ** 2 for n, d in singles.items() for k, p in d])))
gp = []
for label, names, data in groups:
    _, B1 = pred(names, 1, 1.0); _, Ba = pred(names, 1, alpha)
    gp.append(dict(label=label, sumS=B1, B_alpha=Ba, data=data, pred1=[round(pred(names, k, 1.0)[0], 2) for k, _ in data], preda=[round(pred(names, k, alpha)[0], 2) for k, _ in data]))
out['groups'] = gp
json.dump(out, open('play_fit.json', 'w'), indent=1)
print('beta', round(beta, 2), 'alpha', round(alpha, 2), 'rmse a=1', round(out['rmse_alpha1'], 3), 'rmse a', round(out['rmse_alpha'], 3), 'singles rmse', round(out['singles_rmse'], 3))
for n in sorted(S, key=S.get): print(f'{S[n]:7.2f}  {n}')
for g in gp: print(g['label'], round(g['sumS'], 2), round(g['B_alpha'], 2), g['data'], g['pred1'], g['preda'])
