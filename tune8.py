"""Re-tune under GM ruling 2026-11-05: SM bonus only for pins.  Adds Standard entries."""
import random, json
from multiprocessing import Pool
import gurps_grap as GG
from tune7 import v, MATCH, MR
from std8 import PORC, EGDABB, CALF, GAZ
ROSTER = [
 (v('Dabb lizard (young)'), 'Weak*', (2, 3)),
 (v('Dabb lizard (adult)', 'Dabb lizard'), 'Weak*', (3, 5)),
 (v('Dabb lizard (adult)', 'Dabb lizard (old male)', CO=9), 'Standard', (4, 7)),
 (EGDABB, 'Standard', (7, 10)),
 (CALF, 'Standard', (8, 11)),
 (v('Desert monitor', 'Desert monitor (young)', SM=-3), 'Elite', (3, 7)),
 (v('Ostrich chick'), 'Elite', (3, 7)),
 (v('Jackal', 'Jackal (young)'), 'Elite', (4, 8)),
 (v('Striped hyena', 'Striped hyena (yearling)'), 'Elite', (5, 9)),
 (v('Desert wolf', 'Desert wolf (young)'), 'Elite', (4, 8)),
 (GAZ, 'Elite', (5, 9)),
 (v('Caracal', 'Caracal'), 'Apex', (7, 12)),
 (v('Ostrich', 'Ostrich (yearling)'), 'Apex', (8, 16)),
 (v('Jackal', 'Jackal (big male)'), 'Apex', (10, 14)),
 (v('Desert leopard', 'Desert leopard (young)'), 'Apex', (8, 12)),
 (PORC, 'Apex', (5, 12)),
 (v('Desert leopard'), 'Boss', (12, 18)),
 (v('Erg lion', 'Erg lioness'), 'Boss', (13, 20)),
 (v('Ostrich', 'Ostrich (big male)'), 'Boss', (14, 26)),
]
def pw(s, tier, ST, hpx=0, n=300, seed=None):
    if seed is not None: random.seed(seed)
    kp, ke, _ = MATCH[tier]
    return GG.run([GG.pc6()] * kp, [GG.build7(s, ST, hpx)] * ke, n=n, max_rounds=MR)

def tune(item):
    s, tier, (lo, hi) = item
    tgt = MATCH[tier][2]
    random.seed(hash(s['name']) % 10**6)
    w = {ST: pw(s, tier, ST)['win_a'] for ST in range(lo, hi + 1)} if hi - lo <= 4 else None
    if w is None:
        w = {}
        a, b = lo, hi
        w[a], w[b] = pw(s, tier, a)['win_a'], pw(s, tier, b)['win_a']
        while b - a > 1:
            m = (a + b) // 2; w[m] = pw(s, tier, m)['win_a']
            if w[m] > tgt: a = m
            else: b = m
    near = sorted(w, key=lambda k: abs(w[k] - tgt))[:2]
    best = None
    for ST in near:
        for hpx in (-1, 0, 1):
            if ST + s['hp'] + hpx < 2: continue
            x = pw(s, tier, ST, hpx, n=400)['win_a']
            if best is None or abs(x - tgt) < abs(best[2] - tgt): best = (ST, hpx, x)
    ST, hpx, _ = best
    r = pw(s, tier, ST, hpx, n=2000, seed=7)
    t = GG.build7(s, ST, hpx)
    kp, ke, _ = MATCH[tier]
    solo = GG.run([GG.pc6()], [t], n=1000, max_rounds=MR) if (kp, ke) != (1, 1) else r
    rock = GG.run([GG.pc6('rock')] * kp, [t] * ke, n=600, max_rounds=MR)
    note = '' if abs(r['win_a'] - tgt) <= 0.05 else f"off target; scan {dict(sorted((k, round(x, 2)) for k, x in w.items()))}"
    return dict(name=s['name'], tier=tier, ST=ST, HP=t.HP, CO=s['CO'], PR=s['PR'], IN=s['IN'],
                AR=s['AR'], CH=s['CH'], HT=s['HT'], speed=t.speed, move=s['move'], dodge=t.dodge,
                skill=t.skill, dmg=[t.dice, t.add, t.dtype], DR=s['DR'], SM=s['SM'], CR=s['CR'],
                HPT=s['HPT'], cow=s['cow'], vis=s['vis'], spines=s.get('spines'),
                p=r['win_a'], stalemate=r['timeout'], pins=r['pins'], fled=r['fled_b'],
                death=r['a_death_any'], down=r['a_down_mean'], rounds=r['rounds'],
                solo=solo['win_a'], rock=rock['win_a'], note=note)

if __name__ == '__main__':
    with Pool(2) as p:
        out = []
        for r in p.imap_unordered(tune, ROSTER):
            out.append(r); print(json.dumps(r), flush=True)
    json.dump(out, open('tune8.json', 'w'), indent=1)
