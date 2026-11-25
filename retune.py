"""Retune every tiered animal to ~50% at its tier matchup under the Feverish Defense rule
(fp_rule) and the new young-animal HT/FP.  Knobs: ST (damage follows thrust) and HP."""
import sys, json, random
from multiprocessing import Pool
import roster_final as F
import gurps_grap as GG
import erg_trail as E
import fp_rule  # noqa

def variant(name, ST, hpx):
    r = F.R[name]
    n0, a0 = E.thrust(r['ST']); mod = r['dmg'][1] - a0 + 4 * (r['dmg'][0] - n0)
    n, a = E.thrust(ST); a += mod
    while a >= 4: n += 1; a -= 4
    while a < -5 and n > 1: n -= 1; a += 4
    return dict(ST=ST, HP=max(2, ST + r['HP'] - r['ST'] + hpx), dmg=[n, a, r['dmg'][2]])

def run(name, over, n, seed, amb=True, kp=None):
    r = F.R[name]; k, ke = F.MATCH[r['tier']]
    random.seed(seed)
    a = 'B' if (amb and name in F.SURPRISERS) else None
    return GG.run([GG.pc6()] * (kp or k), [F.mk(name, **over)] * (1 if kp else ke), n=n, max_rounds=200, ambush=a)

def tune(name):
    r = F.R[name]; ST0 = r['ST']; h = hash(name) % 10**5
    lo = max(2, ST0 - 3); scan = {}
    for ST in range(lo, ST0 + 7):
        scan[ST] = run(name, variant(name, ST, 0), 250, h + ST)['win_a']
    near = sorted(scan, key=lambda s: abs(scan[s] - 0.5) + 0.01 * abs(s - ST0))[:2]
    best = None
    for ST in near:
        for hpx in (-1, 0, 1):
            v = variant(name, ST, hpx)
            if v['HP'] < 2: continue
            w = run(name, v, 400, h + 31 * ST + hpx)['win_a']
            sc = abs(w - 0.5) + 0.01 * abs(ST - ST0) + 0.005 * abs(hpx)
            if best is None or sc < best[0]: best = (sc, ST, hpx, w)
    _, ST, hpx, _ = best
    v = variant(name, ST, hpx)
    m = run(name, v, 1500, h + 7)
    out = dict(name=name, tier=r['tier'], HT=F.R[name]['HT'], FP=F.R[name].get('FP', F.R[name]['HT']),
               ST0=ST0, HP0=r['HP'], dmg0=r['dmg'], **v, p=round(m['win_a'], 3),
               surprise=round(m.get('surprise_rate', 0), 2), death=round(m['a_death_any'], 2),
               scan={k: round(x, 2) for k, x in scan.items()})
    if name in F.SURPRISERS:
        out['head'] = round(run(name, v, 800, h + 8, amb=False)['win_a'], 3)
    out['solo'] = round(run(name, v, 600, h + 9, amb=False, kp=1)['win_a'], 3)
    return out

if __name__ == '__main__':
    names = [n for n in F.NAMES if F.R[n]['tier'] != 'Beyond']
    names.sort(key=lambda n: -F.MATCH[F.R[n]['tier']][0])          # big fights first
    res = []
    with Pool(2) as p:
        for o in p.imap_unordered(tune, names):
            res.append(o); print(json.dumps(o), flush=True)
    json.dump(res, open('retune.json', 'w'), indent=1)
