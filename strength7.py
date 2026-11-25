"""Strength map v7: grappling, kicks, injury-only morale.  Reference PC = all 6s, bare."""
import random, json, sys
from multiprocessing import Pool
import gurps_grap as GG, gurps_sim3 as S, erg_trail as E
from strength6 import SP6, sp

liz = SP6[0]
SP7 = [
 dict(name='Jird', st=(1, 2), ST=1, hp=1, CO=11, PR=7, IN=2, AR=0, CH=1, HT=11, sk=0, dmg=0, dt='cut',
      DR=0, SM=-5, move=8, CR=False, HPT=False, cow=6, vis=11, note='Fat-tailed sand rat.'),
 dict(name='Cape hare', st=(2, 3), ST=2, hp=1, CO=12, PR=8, IN=2, AR=0, CH=1, HT=11, sk=0, dmg=0, dt='cut',
      DR=0, SM=-3, move=14, CR=False, HPT=False, cow=6, vis=12, note='Cornered hare: claws and kicks.'),
 {**liz, 'name': 'Dabb lizard (young)', 'DR': 0, 'CO': 10, 'st': (2, 4)},
 {**liz, 'name': 'Dabb lizard (adult)', 'CO': 6, 'st': (4, 6)},
 {**SP6[1], 'name': 'Fennec fox', 'st': (2, 4)},
 {**SP6[1], 'name': 'Fennec fox (cornered)', 'cow': 9, 'st': (2, 4)},
 SP6[2],
 {**sp('Ostrich'), 'name': 'Ostrich chick', 'SM': -1, 'st': (3, 6)},
 sp('Desert monitor', st=(4, 13)),
 sp('Ostrich', st=(10, 20)),
 sp('Caracal', name='Caracal', st=(2, 12)),
 sp('Jackal', st=(5, 11)),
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
        r = GG.run([GG.pc6()] * kp, [t] * ke, n=200, max_rounds=200)
        out[f'{kp}v{ke}'] = round(r['win_a'], 3); out[f'{kp}v{ke}_to'] = r['timeout']
        out[f'{kp}v{ke}_pin'] = round(r['pins'], 2)
    return dict(name=s['name'], ST=ST, HP=t.HP, **out)

if __name__ == '__main__':
    jobs = []
    for s in SP7:
        lo, hi = s['st']
        for ST in sorted({lo, (lo + hi) // 2, hi}):
            jobs.append((s, ST))
    with Pool(2) as p:
        res = []
        for r in p.imap(job, jobs):
            res.append(r); print(r, flush=True)
    json.dump(res, open('strength7.json', 'w'), indent=1)
