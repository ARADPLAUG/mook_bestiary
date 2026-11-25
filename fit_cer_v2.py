"""Build the dataset, fit, and validate on held-out encounters."""
import random, math, statistics, json, sys, time
from gurps_sim import *
from real_cer import cer
from hotms import hotms
from cer_v2 import (REF_PARTY, ENGAGE_CAP, rating_vector, predict_x, predict_x_attr, predict_x_duel,
                    gen_creature, fit_logistic, apply_logistic, metrics, party_ehp)

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 5
N_CREATURES = int(sys.argv[2]) if len(sys.argv) > 2 else 90
SIMS = int(sys.argv[3]) if len(sys.argv) > 3 else 400
rng = random.Random(SEED)
random.seed(SEED)

t0 = time.time()
creatures = [gen_creature(rng, i) for i in range(N_CREATURES)]

# For each creature pick encounter sizes that land near the interesting band,
# using the predictor itself to target x ~ 0, plus spread around it.
def find_k50(c, lo=1, hi=60, n=60):
    """Coarse scan for the band size where the party wins about half the time."""
    prev = None
    for k in range(lo, hi + 1):
        rr = run(REF_PARTY, [c] * k, n=n, cap=ENGAGE_CAP)
        w = rr['win_a']
        if rr['timeout'] > 0.5: return None
        if w <= 0.5:
            return k if prev is None else (k if abs(w - .5) < abs(prev[1] - .5) else prev[0])
        prev = (k, w)
    return None

rows = []
skipped = 0
for c in creatures:
    vec = rating_vector(c)
    k50 = find_k50(c)
    if k50 is None:          # party never loses even to 60 of them -> pure fodder
        skipped += 1
        ks = [20, 40, 60]
    else:
        ks = [max(1, k50 - 1), k50, k50 + 1,
              max(1, int(k50 * 0.6)), int(k50 * 1.6) + 1]
    for k in sorted(set(ks)):
        r = run(REF_PARTY, [c] * k, n=SIMS, cap=ENGAGE_CAP)
        if r['timeout'] > 0.02:      # unresolved fights are not losses; drop the row
            continue
        rows.append(dict(
            name=c.name, k=k, win=r['win_a'],
            x_vec=predict_x(vec, k),
            x_att=predict_x_attr(c, k),
            x_duel=predict_x_duel(c, k),
            n_cer=math.log(max(1e-6, sum(cer(t)[2] for t in REF_PARTY) / (k * cer(c)[2]))),
            n_hot=math.log(max(1e-6, sum(hotms(t) for t in REF_PARTY) / (k * hotms(c)))),
            O=vec['O'], T=vec['T'],
        ))
mid = sum(0.05 < r['win'] < 0.95 for r in rows)
print(f"{len(rows)} encounters simulated in {time.time()-t0:.0f}s ({len(rows)*SIMS} fights); "
      f"{mid} in the informative 0.05-0.95 band; {skipped} creatures unkillable-by-numbers", flush=True)

# train/test split by CREATURE, not by row, so no leakage
names = sorted({r['name'] for r in rows})
rng.shuffle(names)
cut = int(0.6 * len(names))
train_names, test_names = set(names[:cut]), set(names[cut:])
train = [r for r in rows if r['name'] in train_names]
test = [r for r in rows if r['name'] in test_names]
print(f"train {len(train)} rows / {len(train_names)} creatures | "
      f"test {len(test)} rows / {len(test_names)} creatures\n")

print(f"{'model':28s} {'train MAE':>9s} {'test MAE':>9s} {'test RMSE':>10s} "
      f"{'test logloss':>13s} {'test within10':>14s}")
results = {}
for label, key in [("additive CER (ln N)", 'n_cer'),
                   ("HotMS (ln N)", 'n_hot'),
                   ("vector, linear time-ratio", 'x_vec'),
                   ("vector, attrition-aware", 'x_att'),
                   ("vector, two-sided attrition", 'x_duel')]:
    b = fit_logistic([r[key] for r in train], [r['win'] for r in train])
    mtr = metrics([apply_logistic(b, r[key]) for r in train], [r['win'] for r in train])
    mte = metrics([apply_logistic(b, r[key]) for r in test], [r['win'] for r in test])
    results[label] = dict(b0=b[0], b1=b[1], train=mtr, test=mte)
    print(f"{label:28s} {mtr['mae']:9.3f} {mte['mae']:9.3f} {mte['rmse']:10.3f} "
          f"{mte['logloss']:13.3f} {mte['within10']:13.0%}")

print("\nfitted links:")
for k, v in results.items():
    print(f"  {k:28s} P(win) = logistic({v['b0']:+.2f} {v['b1']:+.2f} * x)")

# where does the vector rule still fail?
b = (results["vector, two-sided attrition"]['b0'], results["vector, two-sided attrition"]['b1'])
errs = sorted(test, key=lambda r: -abs(apply_logistic(b, r['x_duel']) - r['win']))
print("\nworst held-out misses for the attrition-aware rule:")
for r in errs[:8]:
    c = next(x for x in creatures if x.name == r['name'])
    print(f"  {r['name']:7s} x{r['k']:<3d} pred {apply_logistic(b, r['x_duel']):.2f} "
          f"actual {r['win']:.2f} | skill {c.skill} {c.dice}d{c.add:+d} {c.dtype} "
          f"DR{c.DR} HP{c.HP} par{c.parry} dod{c.dodge} atk{c.attacks}")

json.dump(dict(rows=rows, results=results), open('cer_v2_fit.json', 'w'), indent=1)
print(f"\ntotal {time.time()-t0:.0f}s")
