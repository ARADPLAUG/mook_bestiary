"""Re-size every tiered animal on loose sand (footing.py): shift both ST halves and HP together by k
(damage follows Striking ST), trim HP by +-1; confirm at n=1500 with head-on, solo, deaths, rocks,
and a firm-ground figure at the final size."""
import json, random, zlib
from multiprocessing import Pool
import roster_final as F, gurps_grap as GG, erg_trail as E, fp_rule, footing
D = json.load(open('final_roster_firm.json'))
ROCKS = {'Ostrich (yearling)', 'Ostrich (big male)', 'Camel bull (in rut)'}
seed = lambda *a: zlib.crc32(repr(a).encode()) % 10**6
def variant(n, k=0, hpx=0):
    b = D[n]
    n0, a0 = E.thrust(b['SST']); mod = b['dmg'][1] - a0 + 4 * (b['dmg'][0] - n0)
    S, L = b['SST'] + k, b['LST'] + k
    nd, ad = E.thrust(S); ad += mod
    while ad >= 4: nd += 1; ad -= 4
    while ad < -5 and nd > 1: nd -= 1; ad += 4
    return dict(ST=S, SST=S, LST=L, HT=b['FORT'], ATH=b['ATH'], FORT=b['FORT'], FP=b['FP'],
                HP=max(2, b['HP'] + k + hpx), dmg=[nd, ad, b['dmg'][2]])
def run(n, v, nf, sd, amb=True, kp=None, kit='bare', sand=True):
    footing.FOOTING = sand
    fp_rule.ESTIMATE_FEVERISH = bool(D[n].get('estimate'))
    kpp, ke = F.MATCH[F.R[n]['tier']]
    t = F.mk(n, **v); t.sand = n in footing.ADAPTED
    random.seed(sd)
    return GG.run([GG.pc6(kit)] * (kp or kpp), [t] * (1 if kp else ke), n=nf, max_rounds=200,
                  ambush='B' if (amb and n in F.SURPRISERS) else None)
def tune(n):
    b = D[n]; scan = {}
    for k in range(-6, 5):
        if min(b['SST'], b['LST']) + k < 1: continue
        scan[k] = run(n, variant(n, k), 250, seed(n, k))['win_a']
    near = sorted(scan, key=lambda k: abs(scan[k] - 0.5) + 0.01 * abs(k))[:2]
    best = None
    for k in near:
        for hpx in (-1, 0, 1):
            v = variant(n, k, hpx)
            if hpx and v['HP'] == variant(n, k)['HP']: continue
            w = run(n, v, 400, seed(n, k, hpx))['win_a']
            sc = abs(w - 0.5) + 0.01 * abs(k) + 0.005 * abs(hpx)
            if best is None or sc < best[0]: best = (sc, k, hpx)
    _, k, hpx = best; v = variant(n, k, hpx)
    m = run(n, v, 1500, seed(n, 'confirm'))
    o = dict(name=n, tier=F.R[n]['tier'], k=k, hpx=hpx, **v, p=round(m['win_a'], 3), surprise=round(m.get('surprise_rate', 0), 2),
             death=round(m['a_death_any'], 2), stall=round(m['timeout'], 3), pins=round(m['pins'], 2),
             estimate=bool(D[n].get('estimate')), adapted=('TA' if n in footing.SAND_TA else 'SF' if n in footing.SAND_SF else ''),
             scan={str(a): round(c, 2) for a, c in scan.items()})
    if n in F.SURPRISERS: o['head'] = round(run(n, v, 800, seed(n, 'head'), amb=False)['win_a'], 3)
    o['solo'] = round(run(n, v, 600, seed(n, 'solo'), amb=False, kp=1)['win_a'], 3)
    o['firm'] = round(run(n, v, 800, seed(n, 'firm'), sand=False)['win_a'], 3)
    if n in ROCKS: o['rocks'] = round(run(n, v, 600, seed(n, 'rocks'), amb=False, kit='rock')['win_a'], 3)
    return o
if __name__ == '__main__':
    names = sorted(D, key=lambda n: -F.MATCH[F.R[n]['tier']][0])
    res = []
    with Pool(2) as p:
        for o in p.imap_unordered(tune, names):
            res.append(o); print(json.dumps(o), flush=True)
    json.dump(res, open('sand_tune.json', 'w'), indent=1)
