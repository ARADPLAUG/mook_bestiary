import json, random, statistics
from cer_v3 import gen_creature_v31, predict_x_v32
from cer_v2 import fit_logistic, apply_logistic, metrics
d = json.load(open('cer_v31_fit.json')); rows = d['rows']
rng = random.Random(8); cs = {c.name: c for c in (gen_creature_v31(rng, i) for i in range(70))}
for r in rows: r['x32'] = predict_x_v32(cs[r['name']], r['k'])
names = sorted({r['name'] for r in rows}); rng.shuffle(names)
tr = set(names[:int(0.6 * len(names))])
train = [r for r in rows if r['name'] in tr]; test = [r for r in rows if r['name'] not in tr]
print(f"{'model':38s} {'test MAE':>9s} {'RMSE':>6s} {'logloss':>8s} {'within10':>9s}")
out = {}
for label, key in [("additive CER", 'n_cer'), ("HotMS", 'n_hot'), ("vector v3, consistent aim", 'xc'),
                   ("vector v3.1 (morale by damage)", 'x31'), ("vector v3.2 (morale by landed blows)", 'x32')]:
    b = fit_logistic([r[key] for r in train], [r['win'] for r in train])
    m = metrics([apply_logistic(b, r[key]) for r in test], [r['win'] for r in test])
    out[label] = dict(b0=b[0], b1=b[1], **m)
    print(f"{label:38s} {m['mae']:9.3f} {m['rmse']:6.3f} {m['logloss']:8.3f} {m['within10']:8.0%}")
b = (out["vector v3.2 (morale by landed blows)"]['b0'], out["vector v3.2 (morale by landed blows)"]['b1'])
b1 = (out["vector v3.1 (morale by damage)"]['b0'], out["vector v3.1 (morale by damage)"]['b1'])
print("\nmean error by Cowardice self-control:   v3.2      v3.1")
for sc in (0, 6, 9, 12, 15):
    rs = [r for r in rows if cs[r['name']].cowardice == sc]
    e2 = statistics.mean(apply_logistic(b, r['x32']) - r['win'] for r in rs)
    e1 = statistics.mean(apply_logistic(b1, r['x31']) - r['win'] for r in rs)
    print(f"   SC {sc or 'none':>4}  n={len(rs):3d}             {e2:+.3f}    {e1:+.3f}")
print("by tactics tier (v3.2):", {t: round(statistics.mean(apply_logistic(b, r['x32']) - r['win']
      for r in rows if cs[r['name']].tactics == t), 3) for t in ('naive', 'basic', 'targeted')})
print(f"link: P(win) = logistic({b[0]:+.2f} {b[1]:+.2f} * x)")
d['results'].update(out); json.dump(d, open('cer_v31_fit.json', 'w'), indent=1)
