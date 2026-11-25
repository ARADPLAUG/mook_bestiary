"""Even counts: six per tier.  Weak uses the GM's 1-vs-2 test."""
import random, json, sys
from multiprocessing import Pool
import gurps_grap as GG
from tune7 import v, MR
import tune8
MATCH = {'Weak': (1, 2, 0.5), 'Standard': (1, 1, 0.5), 'Elite': (2, 1, 0.5),
         'Apex': (4, 1, 0.5), 'Boss': (8, 1, 0.5)}
tune8.MATCH = MATCH
def A(name, **kw):
    base = dict(PR=6, AR=0, CR=False, HPT=False, DR=0, sk=0, dmg=0, hp=0, vis=12)
    return {**base, 'name': name, **kw}
ROSTER = [
 ({**v('Dabb lizard (young)')}, 'Weak', (1, 3)),
 (A('Gazelle fawn', ST=3, CO=9, PR=7, IN=3, CH=2, HT=11, dt='cr', SM=-1, move=12, cow=6, vis=12), 'Weak', (2, 5)),
 (A('Houbara bustard', ST=3, CO=8, IN=2, CH=2, HT=11, dt='cr', SM=-2, move=8, cow=6, vis=14), 'Weak', (2, 5)),
 (A('Oryx calf (newborn)', ST=5, CO=7, IN=3, CH=3, HT=12, dt='cr', SM=-1, move=8, cow=6, vis=12), 'Weak', (3, 7)),
 (A('Camel calf (newborn)', ST=6, CO=7, IN=3, CH=3, HT=12, dt='cr', SM=0, move=6, cow=6, vis=11, dmg=1), 'Weak', (4, 8)),
 (A('Goat kid (strayed)', ST=4, CO=8, IN=3, CH=3, HT=12, dt='cr', SM=-1, move=8, cow=6, vis=12), 'Weak', (2, 6)),
 (A('Feral donkey foal', ST=9, CO=9, IN=3, CH=3, HT=12, dt='cr', SM=0, move=10, cow=9, vis=11, dmg=1), 'Standard', (6, 12)),
 (A('Oryx calf', ST=8, CO=9, PR=7, IN=3, CH=3, HT=12, dt='cr', SM=0, move=10, cow=9, vis=12), 'Standard', (5, 11)),
 (A('Sand gazelle (doe)', ST=5, CO=12, PR=8, IN=3, CH=3, HT=11, dt='cr', SM=0, move=14, cow=6, vis=13), 'Standard', (3, 8)),
 (v('Striped hyena', 'Striped hyena'), 'Apex', (8, 15)),
 (v('Honey badger', 'Honey badger'), 'Apex', (5, 12)),
 (v('Erg lion', 'Erg lion (young male)'), 'Boss', (15, 22)),
 (A('Camel bull (in rut)', ST=26, CO=9, IN=3, CH=3, HT=13, dt='cr', SM=2, move=10, cow=0, vis=11, dmg=1, hp=0), 'Boss', (18, 34)),
 (A('Oryx bull', ST=14, CO=11, PR=8, IN=3, CH=3, HT=12, dt='imp', SM=0, move=12, cow=9, vis=13, DR=1), 'Boss', (10, 20)),
]
def run_one(item):
    s, tier, rng = item
    r = tune8.tune((s, tier, rng))
    if tier == 'Weak':      # report the PC's one-on-one odds too
        random.seed(5); t = GG.build7(s, r['ST'], r['HP'] - r['ST'] - s['hp'])
        r['solo'] = GG.run([GG.pc6()], [t], n=1000, max_rounds=MR)['win_a']
    return r
if __name__ == '__main__':
    with Pool(2) as p:
        out = []
        for r in p.imap_unordered(run_one, ROSTER):
            out.append(r); print(json.dumps(r), flush=True)
    json.dump(out, open('tune9.json', 'w'), indent=1)
