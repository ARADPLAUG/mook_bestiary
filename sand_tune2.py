"""Fit every tiered creature to ~50% at its sand tier.  Knobs: k shifts both ST halves and HP together
(range set per creature); then a fine grid of one-half ST tweaks and HP trims; CO shifts allowed only for
the new creatures (their design is free)."""
import json, random, zlib, sys
from multiprocessing import Pool
import sand_roster as SR, roster_final as F, gurps_grap as GG, erg_trail as E, fp_rule, footing
D = SR.BASE
seed = lambda *a: zlib.crc32(repr(a).encode()) % 10**6
ROCKS = {'Ostrich (yearling)'}
def variant(n, k=0, dL=0, dS=0, hpx=0, dCO=0):
    b = D[n]
    n0, a0 = E.thrust(b['SST']); mod = b['dmg'][1] - a0 + 4 * (b['dmg'][0] - n0)
    S, L = b['SST'] + k + dS, b['LST'] + k + dL
    nd, ad = E.thrust(S); ad += mod
    while ad >= 4: nd += 1; ad -= 4
    while ad < -5 and nd > 1: nd -= 1; ad += 4
    v = dict(ST=S, SST=S, LST=L, HT=b['FORT'], ATH=b['ATH'], FORT=b['FORT'], FP=b['FP'],
             HP=max(2, b['HP'] + k + hpx), dmg=[nd, ad, b['dmg'][2]])
    if dCO:
        r = F.R[n]; co = r['CO'] + dCO; sp = (co + r['PR']) / 4
        v.update(CO=co, speed=sp, dodge=int(sp) + 3 + (1 if r['CR'] else 0), skill=r['skill'] + dCO)
    return v
def run(n, v, nf, sd, amb=True, kp=None, kit='bare', sand=True):
    footing.FOOTING = sand
    fp_rule.ESTIMATE_FEVERISH = bool(D[n].get('estimate'))
    kpp, ke = F.MATCH[F.R[n]['tier']]
    t = F.mk(n, **v); t.sand = n in footing.ADAPTED
    random.seed(sd)
    return GG.run([GG.pc6(kit)] * (kp or kpp), [t] * (1 if kp else ke), n=nf, max_rounds=200,
                  ambush='B' if (amb and n in F.SURPRISERS) else None)
def tune(a):
    n, krange, cos = a
    b = D[n]; scan = {}
    for dCO in cos:
        for k in krange:
            if min(b['SST'], b['LST']) + k < 1: continue
            scan[(k, dCO)] = run(n, variant(n, k, dCO=dCO), 250, seed(n, k, dCO))['win_a']
    near = sorted(scan, key=lambda q: abs(scan[q] - 0.5) + 0.01 * abs(q[0]) + 0.02 * abs(q[1]))[:2]
    above = [q for q in scan if scan[q] >= 0.5]; below = [q for q in scan if scan[q] < 0.5]
    if above and below:                                   # straddle the cliff: best on each side
        near = list(dict.fromkeys([min(above, key=lambda q: scan[q]), max(below, key=lambda q: scan[q])] + near))[:3]
    cands = []
    for k, dCO in near:
        for dL, dS in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)):
            for hpx in (-2, -1, 0, 1, 2):
                v = variant(n, k, dL, dS, hpx, dCO)
                if min(v['LST'], v['SST']) < 1: continue
                w = run(n, v, 300, seed(n, k, dL, dS, hpx, dCO))['win_a']
                cands.append((abs(w - .5) + 0.01 * abs(k) + 0.004 * (abs(dL) + abs(dS) + abs(hpx)) + 0.02 * abs(dCO), (k, dL, dS, hpx, dCO)))
    cands.sort()
    best = None
    for _, c in cands[:3]:
        w = run(n, variant(n, *c), 1000, seed(n, c, 'v'))['win_a']
        if best is None or abs(w - .5) < abs(best[0] - .5): best = (w, c)
    c = best[1]; v = variant(n, *c)
    m = run(n, v, 1500, seed(n, 'confirm'))
    o = dict(name=n, tier=F.R[n]['tier'], knobs=dict(zip(('k', 'dL', 'dS', 'hpx', 'dCO'), c)), **v, p=round(m['win_a'], 3),
             surprise=round(m.get('surprise_rate', 0), 2), death=round(m['a_death_any'], 2), stall=round(m['timeout'], 3),
             estimate=bool(D[n].get('estimate')), adapted=('TA' if n in footing.SAND_TA else 'SF' if n in footing.SAND_SF else ''),
             scan={f"{q[0]}/{q[1]}": round(x, 2) for q, x in scan.items()})
    if n in F.SURPRISERS: o['head'] = round(run(n, v, 800, seed(n, 'head'), amb=False)['win_a'], 3)
    o['solo'] = round(run(n, v, 600, seed(n, 'solo'), amb=False, kp=1)['win_a'], 3)
    o['firm'] = round(run(n, v, 800, seed(n, 'firm'), sand=False)['win_a'], 3)
    if n in ROCKS: o['rocks'] = round(run(n, v, 600, seed(n, 'rocks'), amb=False, kit='rock')['win_a'], 3)
    return o
K = range(-3, 4)
JOBS = [(n, K, (0,)) for n, t in SR.SANDTIER.items() if t != 'Beyond' and n not in SR.NEW]
JOBS += [(n, range(-2, 4), (-1, 0, 1)) for n in SR.NEW]
if __name__ == '__main__':
    JOBS.sort(key=lambda j: -F.MATCH[F.R[j[0]]['tier']][0])
    res = []
    with Pool(2) as p:
        for o in p.imap_unordered(tune, JOBS):
            res.append(o); print(json.dumps(o, ensure_ascii=False), flush=True)
    json.dump(res, open('sand_tune2.json', 'w'), indent=1, ensure_ascii=False)
