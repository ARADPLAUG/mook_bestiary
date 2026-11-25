"""Regenerate the dataset on simulator v2.1 and refit (v3.1 rating)."""
import math, random, sys, time, json, statistics
import gurps_sim2 as S
from cer_v3 import (REF_PARTY, ENGAGE_CAP, find_k50, gen_creature_v31, predict_x,
                    predict_x_consistent, predict_x_v31, morale_hp_fraction)
from cer_v2 import fit_logistic, apply_logistic, metrics
from real_cer import cer
from hotms import hotms
SEED, NC, SIMS = 8, 70, 250
rng = random.Random(SEED); random.seed(SEED); t0 = time.time()
cs = [gen_creature_v31(rng, i) for i in range(NC)]
rows = []
for c in cs:
    k50 = find_k50(c)
    ks = [20, 40, 60] if k50 is None else \
         [max(1, k50 - 1), k50, k50 + 1, max(1, int(k50 * 0.6)), int(k50 * 1.6) + 1]
    for k in sorted(set(ks)):
        r = S.run(REF_PARTY, [c] * k, n=SIMS, cap=ENGAGE_CAP)
        if r['timeout'] > 0.02: continue
        rows.append(dict(name=c.name, k=k, win=r['win_a'], fled=r['fled_b'],
                         x3=predict_x(c, k), xc=predict_x_consistent(c, k), x31=predict_x_v31(c, k),
                         n_cer=math.log(sum(cer(t)[2] for t in REF_PARTY) / (k * cer(c)[2])),
                         n_hot=math.log(sum(hotms(t) for t in REF_PARTY) / (k * hotms(c)))))
print(f"{len(rows)} encounters, {len(rows)*SIMS} fights, {time.time()-t0:.0f}s", flush=True)
names = sorted({r['name'] for r in rows}); rng.shuffle(names)
tr = set(names[:int(0.6 * len(names))])
train = [r for r in rows if r['name'] in tr]; test = [r for r in rows if r['name'] not in tr]
print(f"train {len(train)} / test {len(test)} rows\n")
print(f"{'model':38s} {'test MAE':>9s} {'RMSE':>6s} {'logloss':>8s} {'within10':>9s}")
out = {}
for label, key in [("additive CER", 'n_cer'), ("HotMS", 'n_hot'), ("vector v3", 'x3'),
                   ("vector v3, consistent aim", 'xc'), ("vector v3.1 (+ morale)", 'x31')]:
    b = fit_logistic([r[key] for r in train], [r['win'] for r in train])
    m = metrics([apply_logistic(b, r[key]) for r in test], [r['win'] for r in test])
    out[label] = dict(b0=b[0], b1=b[1], **m)
    print(f"{label:38s} {m['mae']:9.3f} {m['rmse']:6.3f} {m['logloss']:8.3f} {m['within10']:8.0%}")
cmap = {c.name: c for c in cs}
b = (out["vector v3.1 (+ morale)"]['b0'], out["vector v3.1 (+ morale)"]['b1'])
bc = (out["vector v3, consistent aim"]['b0'], out["vector v3, consistent aim"]['b1'])
print("\nmean error by Cowardice self-control (v3.1 vs without morale term):")
for sc in (0, 6, 9, 12, 15):
    rs = [r for r in rows if cmap[r['name']].cowardice == sc]
    if not rs: continue
    e1 = statistics.mean(apply_logistic(b, r['x31']) - r['win'] for r in rs)
    e0 = statistics.mean(apply_logistic(bc, r['xc']) - r['win'] for r in rs)
    print(f"   SC {sc or 'none':>4}: n={len(rs):3d}  with morale {e1:+.3f}   without {e0:+.3f}")
print("\nmean error by tactics tier (v3.1):")
for tier in ('naive', 'basic', 'targeted'):
    e = [apply_logistic(b, r['x31']) - r['win'] for r in rows if cmap[r['name']].tactics == tier]
    print(f"   {tier:9s} {statistics.mean(e):+.3f}")
print(f"\nlink: P(win) = logistic({b[0]:+.2f} {b[1]:+.2f} * x)")
json.dump(dict(rows=rows, results=out), open('cer_v31_fit.json', 'w'), indent=1)
print(f"total {time.time()-t0:.0f}s")
