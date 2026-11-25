"""Animals that won't fit their tier on sand: PC side's odds on sand at their firm-ground size, by PC count."""
import json
from multiprocessing import Pool
import sand_tune as T, roster_final as F
MOVERS = ['Houbara bustard', 'Sand gazelle (doe)', 'Ostrich chick', 'Sand gazelle (buck)', 'Striped hyena (yearling)',
          'Honey badger (young)', 'Oryx (yearling)', 'Feral donkey (yearling)', 'Jackal (young)', 'Desert wolf (young)',
          'Ostrich (big male)', 'Camel bull (in rut)']
LADDER = [(1, 2), (1, 1), (2, 1), (4, 1), (8, 1), (16, 1), (32, 1)]
def job(a):
    n, (kp, ke) = a
    v = T.variant(n, 0, 0)
    T.footing.FOOTING = True; T.fp_rule.ESTIMATE_FEVERISH = bool(T.D[n].get('estimate'))
    t = T.F.mk(n, **v); t.sand = n in T.footing.ADAPTED
    T.random.seed(T.seed(n, kp, ke, 'retier'))
    r = T.GG.run([T.GG.pc6()] * kp, [t] * ke, n=400, max_rounds=200, ambush='B' if n in F.SURPRISERS else None)
    return dict(name=n, kp=kp, ke=ke, p=round(r['win_a'], 3), stall=round(r['timeout'], 3))
if __name__ == '__main__':
    jobs = []
    for n in MOVERS:
        i = [m for m in LADDER if m == F.MATCH[F.R[n]['tier']]][0]
        idx = LADDER.index(i)
        jobs += [(n, m) for m in LADDER[idx:idx + 4]]
    with Pool(2) as p: res = list(p.imap_unordered(job, jobs))
    json.dump(res, open('retier.json', 'w'), indent=1)
    for n in MOVERS:
        print(n, [(f"{r['kp']}v{r['ke']}", r['p']) for r in sorted([r for r in res if r['name'] == n], key=lambda r: r['kp'] / r['ke'])])
