"""Tune Erg Trail fauna to the five tiers against the all-6 reference PC (bare hands)."""
import random, json
from multiprocessing import Pool
import erg_trail as E, gurps_sim3 as S
from ref6 import pc6
from strength6 import SP6, sp

MATCH = {'Weak': (1, 2), 'Standard': (1, 1), 'Elite': (2, 1), 'Apex': (4, 1), 'Boss': (8, 1)}
MR = 200
liz = SP6[0]
ROSTER = [
 ({**liz, 'name': 'Dabb lizard (young)', 'DR': 0, 'CO': 9,
   'note': 'Half-grown spiny-tailed lizard; tail spikes not yet hardened.'}, 'Weak', (2, 6)),
 ({**liz, 'name': 'Dabb lizard (adult)'}, 'Standard', (3, 7)),
 (SP6[1], 'Elite', (2, 5)),
 ({**SP6[1], 'name': 'Fennec fox (cornered)', 'cow': 9}, 'Elite', (2, 5)),
 ({**sp('Ostrich'), 'name': 'Ostrich (juvenile)'}, 'Elite', (4, 9)),
 (SP6[2], 'Apex', (2, 6)),
 (sp('Ostrich'), 'Apex', (10, 20)),
 (sp('Jackal'), 'Boss', (5, 12)),
 ({**sp('Caracal'), 'name': 'Caracal (kitten)'}, 'Boss', (2, 5)),
]

def pw(s, tier, ST, hpx=0, n=400, seed=None):
    if seed is not None: random.seed(seed)
    kp, ke = MATCH[tier]
    return S.run([pc6()] * kp, [E.build(s, ST, hpx)] * ke, n=n, max_rounds=MR)

def tune(item):
    s, tier, (lo, hi) = item
    random.seed(hash(s['name']) % 10**6)
    wl, wh = pw(s, tier, lo)['win_a'], pw(s, tier, hi)['win_a']
    note = ''
    if wl < 0.5: note = f'too strong even at ST {lo} ({wl:.2f})'; hi = lo
    elif wh > 0.5: note = f'too weak even at ST {hi} ({wh:.2f})'; lo = hi
    while hi - lo > 1:
        m = (lo + hi) // 2
        if pw(s, tier, m)['win_a'] > 0.5: lo = m
        else: hi = m
    best = None
    for ST in sorted({lo, hi}):
        for hpx in range(-2, 3):
            if ST + s['hp'] + hpx < 2: continue
            w = pw(s, tier, ST, hpx, n=400)['win_a']
            if best is None or abs(w - .5) < abs(best[2] - .5): best = (ST, hpx, w)
    ST, hpx, _ = best
    r = pw(s, tier, ST, hpx, n=3000, seed=7)
    t = E.build(s, ST, hpx)
    solo = S.run([pc6()], [t], n=2000, max_rounds=MR) if MATCH[tier] != (1, 1) else r
    return dict(name=s['name'], tier=tier, ST=ST, HP=t.HP, p=r['win_a'], stalemate=r['timeout'],
                pc_death=r['a_death_any'], fled=r['fled_b'], rounds=r['rounds'],
                solo=solo['win_a'], solo_stalemate=solo['timeout'], note=note,
                dmg=f"{t.dice}d{t.add:+d} {t.dtype}" if t.add else f"{t.dice}d {t.dtype}",
                skill=t.skill, dodge=t.dodge, speed=t.speed)

if __name__ == '__main__':
    with Pool(2) as p:
        out = []
        for r in p.imap_unordered(tune, ROSTER):
            out.append(r); print(r, flush=True)
    json.dump(out, open('tune6.json', 'w'), indent=1)
