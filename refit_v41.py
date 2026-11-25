import json, random, statistics, sys
import cer_v4 as V
import gurps_sim3 as S
from cer_v2 import fit_logistic, apply_logistic, metrics
d = json.load(open('cer_v4_fit.json')); rows = d['rows']
rng = random.Random(9); cs = [V.gen_creature(rng, i) for i in range(70)]; cm = {c.name: c for c in cs}
names = sorted({r['name'] for r in rows}); rng.shuffle(names)
tr = set(names[:int(0.6 * len(names))])
pred = getattr(V, sys.argv[1] if len(sys.argv) > 1 else 'predict_x41')
for r in rows: r['xn'] = pred(cm[r['name']], r['k'])
train = [r for r in rows if r['name'] in tr]; test = [r for r in rows if r['name'] not in tr]
out = {}
for label, key in [("additive CER", 'n_cer'), ("vector v4", 'x4'), ("vector new", 'xn')]:
    b = fit_logistic([r[key] for r in train], [r['win'] for r in train])
    m = metrics([apply_logistic(b, r[key]) for r in test], [r['win'] for r in test])
    out[label] = b
    print(f"{label:14s} test MAE {m['mae']:.3f} RMSE {m['rmse']:.3f} logloss {m['logloss']:.3f} within10 {m['within10']:.0%}")
b = out['vector new']
def grp(label, f):
    g = {}
    for r in rows: g.setdefault(f(cm[r['name']]), []).append(apply_logistic(b, r['xn']) - r['win'])
    print(f"  {label:20s}", {k: (len(v), round(statistics.mean(v), 3)) for k, v in sorted(g.items(), key=str)})
grp("IN band", lambda c: 'IN0-1' if c.IN <= 1 else 'IN2-3' if c.IN <= 3 else 'IN4-5' if c.IN <= 5 else 'person')
grp("animal parry", lambda c: ('animal' if c.IN <= 5 else 'person', c.parry > 0))
grp("Cowardice", lambda c: c.cowardice)
grp("skill", lambda c: '<=10' if c.skill <= 10 else '11-13' if c.skill <= 13 else '14+')
grp("Combat Reflexes", lambda c: c.CR)
print(f"  link: logistic({b[0]:+.2f} {b[1]:+.2f} x)")
json.dump(rows, open('refit_rows.json', 'w'))
