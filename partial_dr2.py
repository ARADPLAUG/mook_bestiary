"""Partial DR follow-up: keep the adult striped hyena's Striking ST >= the yearling's.
Adult tuned to S6 L10 HP11; try the yearling at S6, and confirm the young wolf and yearling at current sizes."""
import json
from partial_dr import setup, S, KEYS, T, F, RF
from multiprocessing import Pool
def v(n, **u):
    b = {k: S[n][k] for k in KEYS}; b.update(u)
    nd, ad = T.E.thrust(b['SST']) if hasattr(T, 'E') else (None, None)
    return b
import erg_trail as E
def dmg_for(n, sst):
    o = S[n]; n0, a0 = E.thrust(o['SST']); mod = o['dmg'][1] - a0 + 4 * (o['dmg'][0] - n0)
    nd, ad = E.thrust(sst); ad += mod
    while ad >= 4: nd += 1; ad -= 4
    while ad < -5 and nd > 1: nd -= 1; ad += 4
    return [nd, ad, o['dmg'][2]]
def full(a):
    setup(); RF.PI_MODE = 'fixed'
    n, u = a; b = {k: S[n][k] for k in KEYS}; b.update(u)
    if 'SST' in u: b['ST'] = u['SST']; b['dmg'] = dmg_for(n, u['SST'])
    m = T.run(n, b, 1500, T.seed(n, 'pdr2', repr(u)))
    o = dict(name=n, u=u, **b, p=round(m['win_a'], 3), surprise=round(m.get('surprise_rate', 0), 2), death=round(m['a_death_any'], 2), stall=round(m['timeout'], 3))
    if n in F.SURPRISERS: o['head'] = round(T.run(n, b, 800, T.seed(n, 'pdr2h', repr(u)), amb=False)['win_a'], 3)
    o['solo'] = round(T.run(n, b, 600, T.seed(n, 'pdr2s', repr(u)), amb=False, kp=1)['win_a'], 3)
    o['firm'] = round(T.run(n, b, 800, T.seed(n, 'pdr2f', repr(u)), sand=False)['win_a'], 3)
    return o
if __name__ == '__main__':
    J = [('Striped hyena (yearling)', dict(SST=6)), ('Striped hyena (yearling)', dict(SST=6, LST=6)), ('Striped hyena (yearling)', dict(SST=6, HP=8)),
         ('Striped hyena (yearling)', dict(SST=6, LST=6, HP=8)), ('Striped hyena (yearling)', dict()),
         ('Striped hyena', dict(SST=6, HP=11)), ('Desert wolf (young)', dict())]
    out = []
    with Pool(2) as p:
        for o in p.imap_unordered(full, J): out.append(o); print({k: o[k] for k in ('name', 'u', 'LST', 'SST', 'HP', 'dmg', 'p', 'firm', 'solo', 'death') }, o.get('head'), flush=True)
    json.dump(out, open('partial_dr2.json', 'w'), indent=1)
