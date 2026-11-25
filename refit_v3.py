import json, random, statistics, math
from cer_v3 import gen_creature, predict_x_capped
from cer_v2 import fit_logistic, apply_logistic, metrics
d = json.load(open('cer_v3_fit.json')); rows = d['rows']
rng = random.Random(7); cs = {c.name: c for c in (gen_creature(rng, i) for i in range(70))}
for frac in (0.5, 1.0, 1.5, 2.0):
    for r in rows: r[f'xc{frac}'] = predict_x_capped(cs[r['name']], r['k'], cap_frac=frac)
# same split as cer_v3 (rng continues after generating 70 creatures)
names = sorted({r['name'] for r in rows}); rng.shuffle(names)
cut = int(0.6 * len(names)); tr = set(names[:cut])
train = [r for r in rows if r['name'] in tr]; test = [r for r in rows if r['name'] not in tr]
print(f"{'model':34s} {'train MAE':>9s} {'test MAE':>9s} {'RMSE':>6s} {'logloss':>8s} {'within10':>9s}")
out = {}
for label, key in [("additive CER", 'n_cer'), ("HotMS", 'n_hot'), ("vector v3 (uncapped)", 'x')] + \
                  [(f"vector v3, overkill cap {f}xHP", f'xc{f}') for f in (0.5, 1.0, 1.5, 2.0)]:
    b = fit_logistic([r[key] for r in train], [r['win'] for r in train])
    mtr = metrics([apply_logistic(b, r[key]) for r in train], [r['win'] for r in train])
    mte = metrics([apply_logistic(b, r[key]) for r in test], [r['win'] for r in test])
    out[label] = (b, mte, key)
    print(f"{label:34s} {mtr['mae']:9.3f} {mte['mae']:9.3f} {mte['rmse']:6.3f} {mte['logloss']:8.3f} {mte['within10']:8.0%}")
best = min((k for k in out if 'cap' in k), key=lambda k: out[k][1]['mae'])
b, _, key = out[best]
print(f"\nresiduals by tactics tier, {best}:")
for tier in ('naive', 'basic', 'targeted'):
    e = [apply_logistic(b, r[key]) - r['win'] for r in rows if cs[r['name']].tactics == tier]
    print(f"   {tier:9s} mean err {statistics.mean(e):+.3f}  MAE {statistics.mean(map(abs, e)):.3f}")
e = [apply_logistic(b, r[key]) - r['win'] for r in rows if r['k'] <= 3]
print(f"   bands of 1-3 mean err {statistics.mean(e):+.3f}")
print(f"\nlink: P(win) = logistic({b[0]:+.2f} {b[1]:+.2f} * x)")
