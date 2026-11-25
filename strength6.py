"""Strength map of Erg Trail fauna against the all-6 reference PC."""
import random, json, sys
from multiprocessing import Pool
import erg_trail as E, gurps_sim3 as S
from ref6 import pc6

def sp(key, **kw):
    base = next(s for s in E.SPECIES if s['name'].startswith(key))
    return {**base, **kw}

SP6 = [
 dict(name='Spiny-tailed lizard', tier='?', st=(2, 6), ST=4, hp=1, CO=7, PR=6, IN=1, AR=0, CH=1, HT=12,
      sk=1, dmg=0, dt='cr', DR=1, SM=-3, move=5, CR=False, HPT=False, cow=6, vis=11,
      note='Dabb lizard. Spiked tail lash, mostly bluff; bolts for its burrow.'),
 dict(name='Fennec fox', tier='?', st=(2, 4), ST=3, hp=0, CO=13, PR=9, IN=4, AR=2, CH=4, HT=11,
      sk=1, dmg=0, dt='cut', DR=0, SM=-3, move=10, CR=False, HPT=False, cow=6, vis=13,
      note='Big-eared sand fox. Bites when cornered, otherwise vanishes.'),
 dict(name='Sand cat', tier='?', st=(2, 5), ST=4, hp=0, CO=14, PR=10, IN=3, AR=0, CH=2, HT=12,
      sk=2, dmg=0, dt='cut', DR=0, SM=-3, move=9, CR=True, HPT=False, cow=9, vis=14,
      note='Small, fierce dune cat. Fights hard for a moment, then gone.'),
 sp('Desert monitor', st=(4, 13)),
 sp('Ostrich', st=(8, 18)),
 sp('Caracal', name='Caracal', st=(4, 12), note='Desert lynx. Explosive and very hard to hit.'),
 sp('Jackal', st=(4, 11), note='Golden jackal of the ridgelines; pairs and loose packs.'),
 sp('Honey badger', st=(5, 10)),
 sp('Striped hyena', st=(6, 14)),
 sp('Desert wolf', st=(5, 12)),
 sp('Desert leopard', st=(10, 18)),
 sp('Erg lion', st=(16, 26)),
]
FORMATS = [(1, 2), (1, 1), (2, 1), (4, 1), (8, 1), (16, 1)]

def job(args):
    s, ST = args
    random.seed(hash((s['name'], ST)) % 10**6)
    t = E.build(s, ST)
    out = {}
    for kp, ke in FORMATS:
        r = S.run([pc6()] * kp, [t] * ke, n=300, max_rounds=200)
        out[f'{kp}v{ke}'] = round(r['win_a'], 3)
        out[f'{kp}v{ke}_to'] = r['timeout']
    return dict(name=s['name'], ST=ST, HP=t.HP, **out)

if __name__ == '__main__':
    jobs = []
    for s in SP6:
        lo, hi = s['st']
        for ST in sorted({lo, (lo + hi) // 2, hi}):
            jobs.append((s, ST))
    with Pool(2) as p:
        res = []
        for r in p.imap(job, jobs):
            res.append(r); print(r, flush=True)
    json.dump(res, open('strength6.json', 'w'), indent=1)
