"""Re-size every tiered animal under its ST/HT split: shift both ST halves by k together (damage
follows Striking ST), trim HP; confirm at n=1500 with head-on, solo, deaths and rocks."""
import json, random, zlib, sys
from multiprocessing import Pool
import roster_final as F, gurps_grap as GG, erg_trail as E, fp_rule
from split_roster import SPLIT, YOUNG_FP
D = json.load(open('final_roster.json'))
ROCKS = {'Ostrich (yearling)', 'Ostrich (big male)', 'Camel bull (in rut)'}
seed = lambda *a: zlib.crc32(repr(a).encode()) % 10**6
def base(n):
    if n in D: return D[n]
    r = F.R[n]; return dict(ST=r['ST'], HP=r['HP'], dmg=r['dmg'], HT=r['HT'], estimate=False, tier=r['tier'])
def variant(n, k=0, hpx=0):
    b = base(n); L, S, A, Fo, _ = SPLIT[n]
    n0, a0 = E.thrust(b['ST']); mod = b['dmg'][1] - a0 + 4 * (b['dmg'][0] - n0)
    nd, ad = E.thrust(S + k); ad += mod
    while ad >= 4: nd += 1; ad -= 4
    while ad < -5 and nd > 1: nd -= 1; ad += 4
    return dict(ST=S + k, SST=S + k, LST=L + k, HT=Fo, ATH=A, FORT=Fo, FP=YOUNG_FP.get(n, A),
                HP=max(2, b['HP'] + hpx), dmg=[nd, ad, b['dmg'][2]])
def run(n, v, nf, sd, amb=True, kp=None, kit='bare'):
    fp_rule.ESTIMATE_FEVERISH = bool(base(n).get('estimate'))
    kpp, ke = F.MATCH[F.R[n]['tier']]
    random.seed(sd)
    a = 'B' if (amb and n in F.SURPRISERS) else None
    return GG.run([GG.pc6(kit)] * (kp or kpp), [F.mk(n, **v)] * (1 if kp else ke), n=nf, max_rounds=200, ambush=a)
def tune(n):
    L, S, *_ = SPLIT[n]
    scan = {}
    for k in range(-3, 4):
        if min(L, S) + k < 1: continue
        scan[k] = run(n, variant(n, k), 250, seed(n, k))['win_a']
    near = sorted(scan, key=lambda k: abs(scan[k] - 0.5) + 0.01 * abs(k))[:2]
    best = None
    for k in near:
        for hpx in (-1, 0, 1):
            v = variant(n, k, hpx)
            if v['HP'] < 2 or (hpx and v['HP'] == variant(n, k)['HP']): continue
            w = run(n, v, 400, seed(n, k, hpx))['win_a']
            sc = abs(w - 0.5) + 0.01 * abs(k) + 0.005 * abs(hpx)
            if best is None or sc < best[0]: best = (sc, k, hpx)
    _, k, hpx = best
    v = variant(n, k, hpx)
    m = run(n, v, 1500, seed(n, 'confirm'))
    out = dict(name=n, tier=F.R[n]['tier'], k=k, hpx=hpx, **v, p=round(m['win_a'], 3), surprise=round(m.get('surprise_rate', 0), 2),
               death=round(m['a_death_any'], 2), stall=round(m['timeout'], 3), pins=round(m['pins'], 2),
               estimate=bool(base(n).get('estimate')), scan={str(a): round(b, 2) for a, b in scan.items()})
    if n in F.SURPRISERS:
        h = run(n, v, 800, seed(n, 'head'), amb=False); out.update(head=round(h['win_a'], 3))
    out['solo'] = round(run(n, v, 600, seed(n, 'solo'), amb=False, kp=1)['win_a'], 3)
    if n in ROCKS:
        out['rocks'] = round(run(n, v, 600, seed(n, 'rocks'), amb=False, kit='rock')['win_a'], 3)
    return out
if __name__ == '__main__':
    names = [n for n in F.NAMES if F.R[n]['tier'] != 'Beyond']
    names.sort(key=lambda n: -F.MATCH[F.R[n]['tier']][0])
    res = []
    with Pool(2) as p:
        for o in p.imap_unordered(tune, names):
            res.append(o); print(json.dumps(o), flush=True)
    json.dump(res, open('split_tune.json', 'w'), indent=1)
