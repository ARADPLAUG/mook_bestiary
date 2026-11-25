import json
from multiprocessing import Pool
import split_tune as T
BASEHP = lambda n: T.base(n)['HP']
C = {'Camel calf': [(0, 7), (0, 8), (1, 5), (1, 4)],
     'Sand gazelle (doe)': [(-1, 8), (-1, 9), (-2, 7), (-2, 8)],
     'Striped hyena': [(0, 8), (0, 7), (-1, 10), (-1, 11)],
     'Camel calf (newborn)': [(2, 8), (2, 9), (3, 6), (3, 5)],
     'Feral donkey foal': [(0, 5), (-1, 6), (-1, 7)],
     'Houbara bustard': [(0, 3), (0, 4), (1, 4), (1, 2)],
     'Honey badger (young)': [(-2, 5), (-3, 6), (-3, 7)]}
def ev(a):
    n, k, hp = a
    v = T.variant(n, k, hp - BASEHP(n))
    return dict(name=n, k=k, HP=v['HP'], p=round(T.run(n, v, 1000, T.seed(n, k, hp, 'p2'))['win_a'], 3))
def full(a):
    n, k, hp = a
    v = T.variant(n, k, hp - BASEHP(n))
    m = T.run(n, v, 1500, T.seed(n, 'confirm2'))
    o = dict(name=n, tier=T.F.R[n]['tier'], k=k, hpx=hp - BASEHP(n), **v, p=round(m['win_a'], 3), surprise=round(m.get('surprise_rate', 0), 2),
             death=round(m['a_death_any'], 2), stall=round(m['timeout'], 3), pins=round(m['pins'], 2), estimate=bool(T.base(n).get('estimate')))
    if n in T.F.SURPRISERS: o['head'] = round(T.run(n, v, 800, T.seed(n, 'head2'), amb=False)['win_a'], 3)
    o['solo'] = round(T.run(n, v, 600, T.seed(n, 'solo2'), amb=False, kp=1)['win_a'], 3)
    return o
if __name__ == '__main__':
    jobs = [(n, k, hp) for n, cs in C.items() for k, hp in cs]
    with Pool(2) as p:
        res = list(p.imap(ev, jobs))
    for r in res: print(json.dumps(r), flush=True)
    best = {}
    for r in res:
        sc = abs(r['p'] - 0.5) + 0.01 * abs(r['k'])
        if r['name'] not in best or sc < best[r['name']][0]: best[r['name']] = (sc, r)
    with Pool(2) as p:
        fin = list(p.imap(full, [(n, r['k'], r['HP']) for n, (_, r) in best.items()]))
    for o in fin: print('FINAL', json.dumps(o), flush=True)
    json.dump(fin, open('split_pass2.json', 'w'), indent=1)
