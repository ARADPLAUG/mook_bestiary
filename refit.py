"""Refit offline: creatures regenerate deterministically from the seed, so the
stored win rates can be reused without re-simulating."""
import json, math, random, statistics, sys
from gurps_sim import *
from real_cer import cer
from hotms import hotms
from cer_v2 import *
from cer_v2 import predict_x_duel, predict_x_duel2

SEED, N = 5, 70
rng = random.Random(SEED)
creatures = {c.name: c for c in (gen_creature(rng, i) for i in range(N))}
d = json.load(open('cer_v2_fit.json'))
rows = d['rows']
for r in rows:
    r['x_duel'] = predict_x_duel(creatures[r['name']], r['k'])
    r['x_duel2'] = predict_x_duel2(creatures[r['name']], r['k'])

names = sorted(creatures); rng2 = random.Random(SEED); rng2.shuffle(names)
# reproduce the original split exactly
rng_orig = random.Random(SEED)
[gen_creature(rng_orig, i) for i in range(N)]
nm = sorted({r['name'] for r in rows}); rng_orig.shuffle(nm)
cut = int(0.6 * len(nm)); tr, te = set(nm[:cut]), set(nm[cut:])
train = [r for r in rows if r['name'] in tr]; test = [r for r in rows if r['name'] in te]
print(f"train {len(train)} rows / {len(tr)} creatures | test {len(test)} rows / {len(te)} creatures\n")
print(f"{'model':30s} {'train MAE':>9s} {'test MAE':>9s} {'test RMSE':>10s} {'logloss':>9s} {'within10':>9s}")
out = {}
for label, key in [("additive CER (ln N)", 'n_cer'), ("HotMS (ln N)", 'n_hot'),
                   ("vector, one-sided attrition", 'x_att'),
                   ("vector, two-sided attrition", 'x_duel'),
                   ("vector, two-sided + defence decay", 'x_duel2')]:
    b = fit_logistic([r[key] for r in train], [r['win'] for r in train])
    a_tr = metrics([apply_logistic(b, r[key]) for r in train], [r['win'] for r in train])
    a_te = metrics([apply_logistic(b, r[key]) for r in test], [r['win'] for r in test])
    out[label] = (b, a_te)
    print(f"{label:30s} {a_tr['mae']:9.3f} {a_te['mae']:9.3f} {a_te['rmse']:10.3f} "
          f"{a_te['logloss']:9.3f} {a_te['within10']:8.0%}")
print()
for k, (b, m) in out.items():
    print(f"  {k:30s} P(win) = logistic({b[0]:+.2f} {b[1]:+.2f} * x)")
b = out["vector, two-sided + defence decay"][0]
errs = sorted(test, key=lambda r: -abs(apply_logistic(b, r['x_duel2']) - r['win']))
print("\nworst held-out misses, two-sided rule:")
for r in errs[:8]:
    c = creatures[r['name']]
    print(f"  {r['name']:7s} x{r['k']:<3d} pred {apply_logistic(b, r['x_duel2']):.2f} actual {r['win']:.2f}"
          f" | skill {c.skill} {c.dice}d{c.add:+d} {c.dtype} DR{c.DR} HP{c.HP} par{c.parry} dod{c.dodge}")
json.dump({k: {'b0': v[0][0], 'b1': v[0][1], **v[1]} for k, v in out.items()}, open('refit.json','w'), indent=1)
