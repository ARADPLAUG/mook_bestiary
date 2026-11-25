"""Tune Erg Trail fauna under grappling + injury-only morale (reference PC, bare hands)."""
import random, json, sys
from multiprocessing import Pool
import gurps_grap as GG, erg_trail as E
from strength7 import SP7
by = {s['name']: s for s in SP7}
def v(name, new=None, **kw):
    s = {**by[name], **kw}
    if new: s['name'] = new
    return s
MATCH = {'Weak*': (1, 1, 0.85), 'Standard': (1, 1, 0.5), 'Elite': (2, 1, 0.5),
         'Apex': (4, 1, 0.5), 'Boss': (8, 1, 0.5)}
MR = 200
ROSTER = [
 (v('Dabb lizard (adult)', 'Dabb lizard'), 'Weak*', (3, 6)),
 (v('Desert monitor', 'Desert monitor (hatchling)'), 'Weak*', (2, 5)),
 (v('Desert monitor', 'Desert monitor (young)'), 'Standard', (4, 9)),
 (v('Dabb lizard (adult)', 'Dabb lizard (old male)', CO=8), 'Standard', (4, 7)),
 (v('Ostrich chick'), 'Elite', (3, 7)),
 (v('Jackal', 'Jackal (young)'), 'Elite', (4, 8)),
 (v('Desert wolf', 'Desert wolf (young)'), 'Elite', (4, 8)),
 (v('Striped hyena', 'Striped hyena (yearling)'), 'Elite', (5, 9)),
 (v('Caracal', 'Caracal (kitten)'), 'Elite', (2, 4)),
 (v('Jackal', 'Jackal (big male)'), 'Apex', (10, 14)),
 (v('Caracal', 'Caracal (adult)'), 'Apex', (7, 12)),
 (v('Desert leopard', 'Desert leopard (young)'), 'Apex', (8, 12)),
 (v('Ostrich'), 'Apex', (8, 14)),
 (v('Desert leopard'), 'Boss', (12, 17)),
 (v('Erg lion', 'Erg lion (lioness)'), 'Boss', (13, 18)),
 (v('Ostrich', 'Ostrich (big male)'), 'Boss', (14, 22)),
]

def pw(s, tier, ST, hpx=0, n=300, seed=None):
    if seed is not None: random.seed(seed)
    kp, ke, _ = MATCH[tier]
    return GG.run([GG.pc6()] * kp, [E.build(s, ST, hpx)] * ke, n=n, max_rounds=MR)

def tune(item):
    s, tier, (lo, hi) = item
    tgt = MATCH[tier][2]
    random.seed(hash(s['name']) % 10**6)
    wl, wh = pw(s, tier, lo)['win_a'], pw(s, tier, hi)['win_a']
    note = ''
    if wl < tgt: note = f'too strong even at ST {lo} ({wl:.2f})'; hi = lo
    elif wh > tgt: note = f'too weak even at ST {hi} ({wh:.2f})'; lo = hi
    while hi - lo > 1:
        m = (lo + hi) // 2
        if pw(s, tier, m)['win_a'] > tgt: lo = m
        else: hi = m
    best = None
    for ST in sorted({lo, hi}):
        for hpx in (-1, 0, 1):
            if ST + s['hp'] + hpx < 2: continue
            w = pw(s, tier, ST, hpx)['win_a']
            if best is None or abs(w - tgt) < abs(best[2] - tgt): best = (ST, hpx, w)
    ST, hpx, _ = best
    r = pw(s, tier, ST, hpx, n=2000, seed=7)
    t = E.build(s, ST, hpx)
    solo = GG.run([GG.pc6()], [t], n=1000, max_rounds=MR) if MATCH[tier][:2] != (1, 1) else r
    rock = GG.run([GG.pc6('rock')] * MATCH[tier][0], [t] * MATCH[tier][1], n=600, max_rounds=MR)
    return dict(name=s['name'], tier=tier, ST=ST, HP=t.HP, CO=s['CO'], PR=s['PR'], IN=s['IN'],
                AR=s['AR'], CH=s['CH'], HT=s['HT'], speed=t.speed, move=s['move'], dodge=t.dodge,
                skill=t.skill, dmg=[t.dice, t.add, t.dtype], DR=s['DR'], SM=s['SM'], CR=s['CR'],
                HPT=s['HPT'], cow=s['cow'], vis=s['vis'],
                p=r['win_a'], stalemate=r['timeout'], pins=r['pins'], fled=r['fled_b'],
                death=r['a_death_any'], down=r['a_down_mean'], rounds=r['rounds'],
                solo=solo['win_a'], rock=rock['win_a'], note=note)

if __name__ == '__main__':
    with Pool(2) as p:
        out = []
        for r in p.imap_unordered(tune, ROSTER):
            out.append(r); print(json.dumps(r), flush=True)
    json.dump(out, open('tune7.json', 'w'), indent=1)
