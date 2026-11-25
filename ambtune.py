"""Re-size ambush hunters so their blended ambush odds are 50% at their tier's matchup."""
import random, json, sys
from multiprocessing import Pool
import gurps_grap as GG
import tune9, tune8
from confirm9 import CH
from danger import STEALTH
R = {s['name']: s for s, t, _ in tune8.ROSTER}
R.update({s['name']: s for s, t, _ in tune9.ROSTER})
R['Cheetah'] = CH
MATCH = {'Elite': 2, 'Apex': 4, 'Boss': 8}
HUNT = [('Desert monitor (young)', 'Elite', range(2, 6)), ('Jackal (young)', 'Elite', range(2, 6)),
        ('Desert wolf (young)', 'Elite', range(2, 6)), ('Caracal', 'Apex', range(4, 10)),
        ('Jackal (big male)', 'Apex', range(5, 11)), ('Desert leopard (young)', 'Apex', range(5, 12)),
        ('Desert leopard', 'Boss', range(7, 15)), ('Erg lioness', 'Boss', range(9, 20)),
        ('Cheetah', 'Boss', range(7, 14))]
def mk(name, ST, hpx=0):
    t = GG.build7(R[name], ST, hpx); t.stealth = STEALTH[name]; return t
def pw(name, tier, ST, hpx=0, n=300, amb='B', seed=None):
    if seed is not None: random.seed(seed)
    return GG.run([GG.pc6()] * MATCH[tier], [mk(name, ST, hpx)], n=n, max_rounds=200, ambush=amb)
def tune(item):
    name, tier, rng = item
    random.seed(hash(name) % 10**6)
    scan = {ST: pw(name, tier, ST)['win_a'] for ST in rng}
    near = sorted(scan, key=lambda k: abs(scan[k] - 0.5))[:2]
    best = None
    for ST in near:
        for hpx in (-1, 0, 1):
            if ST + R[name]['hp'] + hpx < 2: continue
            w = pw(name, tier, ST, hpx, n=400)['win_a']
            if best is None or abs(w - 0.5) < abs(best[2] - 0.5): best = (ST, hpx, w)
    ST, hpx, _ = best
    r = pw(name, tier, ST, hpx, n=1500, seed=11)
    base = pw(name, tier, ST, hpx, n=1000, amb=None, seed=12)
    t = mk(name, ST, hpx)
    return dict(name=name, tier=tier, ST=ST, HP=t.HP, dmg=[t.dice, t.add, t.dtype], skill=t.skill,
                dodge=t.dodge, stealth=t.stealth, amb=r['win_a'], surprise=r['surprise_rate'],
                death=r['a_death_any'], base=base['win_a'], scan={k: round(v, 2) for k, v in scan.items()})
if __name__ == '__main__':
    with Pool(2) as p:
        out = []
        for o in p.imap_unordered(tune, HUNT):
            out.append(o); print(json.dumps(o), flush=True)
    json.dump(out, open('ambtune.json', 'w'), indent=1)
