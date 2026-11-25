import json, random, statistics
from multiprocessing import Pool
import cer_v4 as V, cer_rate as R
def one(args):
    c, seed = args
    k50, s = R.curve_of(c, seed=seed)
    with open('rate_progress.txt', 'a') as f: f.write(f"{c.name} {k50} {s}\n")
    return c.name, (k50, s)
if __name__ == '__main__':
    rng = random.Random(9); cs = [V.gen_creature(rng, i) for i in range(70)]
    with Pool(2) as p:
        res = dict(p.imap_unordered(one, [(c, 555000 + i) for i, c in enumerate(cs)]))
    json.dump(res, open('rate_curves.json', 'w'))
    rows = json.load(open('refit_rows.json')); cm = {c.name: c for c in cs}
    e = []; groups = {}
    for r in rows:
        k50, s = res[r['name']]
        p = R.p_win2(k50, s, r['k']); err = p - r['win']; e.append(err)
        c = cm[r['name']]
        g = 'IN0-3' if c.IN <= 3 else 'IN4-5' if c.IN <= 5 else 'person'
        groups.setdefault(g, []).append(err)
        if c.cowardice in (6, 9): groups.setdefault('SC6/9', []).append(err)
    print(f"two-number measured rating vs {len(rows)} independently simulated encounters:")
    print(f"  MAE {statistics.mean(map(abs, e)):.3f}  RMSE {statistics.mean(x*x for x in e)**.5:.3f}  "
          f"within10 {sum(abs(x) <= .1 for x in e)/len(e):.0%}")
    print("  bias:", {k: round(statistics.mean(v), 3) for k, v in groups.items()})
