import json
from multiprocessing import Pool
import split_tune as T, erg_trail as E
def var(n, L, S, HP):
    v = T.variant(n, 0, 0); b = T.base(n)
    n0, a0 = E.thrust(b['ST']); mod = b['dmg'][1] - a0 + 4 * (b['dmg'][0] - n0)
    nd, ad = E.thrust(S); ad += mod
    while ad >= 4: nd += 1; ad -= 4
    while ad < -5 and nd > 1: nd -= 1; ad += 4
    v.update(ST=S, SST=S, LST=L, HP=HP, dmg=[nd, ad, b['dmg'][2]]); return v
C = {'Camel calf': [(9, 6, 7), (8, 7, 7), (9, 6, 6)],
     'Striped hyena': [(9, 11, 8), (10, 10, 8), (9, 11, 9)],
     'Sand gazelle (doe)': [(6, 6, 8), (5, 7, 8), (6, 6, 7)],
     'Camel calf (newborn)': [(9, 6, 8), (8, 7, 8), (9, 6, 7)]}
def ev(a):
    n, L, S, HP = a
    return dict(name=n, L=L, S=S, HP=HP, p=round(T.run(n, var(n, L, S, HP), 1000, T.seed(n, L, S, HP, 'p3'))['win_a'], 3))
def full(a):
    n, L, S, HP = a; v = var(n, L, S, HP)
    m = T.run(n, v, 1500, T.seed(n, 'confirm3'))
    o = dict(name=n, tier=T.F.R[n]['tier'], **v, p=round(m['win_a'], 3), surprise=round(m.get('surprise_rate', 0), 2),
             death=round(m['a_death_any'], 2), stall=round(m['timeout'], 3), pins=round(m['pins'], 2), estimate=bool(T.base(n).get('estimate')))
    o['solo'] = round(T.run(n, v, 600, T.seed(n, 'solo3'), amb=False, kp=1)['win_a'], 3)
    return o
if __name__ == '__main__':
    jobs = [(n, *c) for n, cs in C.items() for c in cs]
    with Pool(2) as p: res = list(p.imap(ev, jobs))
    for r in res: print(json.dumps(r), flush=True)
    best = {}
    for r in res:
        if r['name'] not in best or abs(r['p'] - .5) < abs(best[r['name']]['p'] - .5): best[r['name']] = r
    with Pool(2) as p: fin = list(p.imap(full, [(n, r['L'], r['S'], r['HP']) for n, r in best.items()]))
    for o in fin: print('FINAL', json.dumps(o), flush=True)
    json.dump(fin, open('split_pass3.json', 'w'), indent=1)
