"""Final confirmation at the chosen sizes, under fp_rule + the grab-helper fix."""
import json, random
from multiprocessing import Pool
import retune as RT, roster_final as F, gurps_grap as GG
PICK = {'Oryx calf (newborn)': (3, 3), 'Gazelle fawn (newborn)': (3, 3), 'Goat kid (newborn, strayed)': (4, 4),
        'Houbara bustard': (3, 3), 'Camel calf (newborn)': (5, 6), 'Donkey foal (newborn)': (5, 3),
        'Dabb lizard': (6, 6), 'Egyptian dabb': (8, 9), 'Camel calf': (7, 7), 'Feral donkey foal': (9, 7),
        'Oryx calf': (9, 8), 'Sand gazelle (doe)': (8, 8),
        'Ostrich chick': (4, 4), 'Sand gazelle (buck)': (7, 8), 'Striped hyena (yearling)': (6, 8),
        'Honey badger (young)': (4, 5), 'Oryx (yearling)': (9, 8), 'Feral donkey (yearling)': (10, 12),
        'Ostrich (yearling)': (14, 14), 'Striped hyena': (10, 9), 'Honey badger': (7, 10),
        'Desert monitor (young)': (7, 9), 'Jackal (young)': (4, 5), 'Desert wolf (young)': (4, 7),
        'Ostrich (big male)': (21, 21), 'Camel bull (in rut)': (29, 31), 'Oryx bull': (16, 17),
        'Cheetah': (9, 7), 'Caracal': (9, 9), 'Jackal (big male)': (9, 11)}
ROCKS = {'Ostrich (yearling)', 'Ostrich (big male)', 'Camel bull (in rut)'}
def over(name):
    ST, HP = PICK[name]; r = F.R[name]
    return RT.variant(name, ST, HP - (ST + r['HP'] - r['ST']))
def job(name):
    v = over(name); r = F.R[name]; kp, ke = F.MATCH[r['tier']]; h = hash(name) % 10**5
    m = RT.run(name, v, 1500, h + 101)
    out = dict(name=name, tier=r['tier'], HT=r['HT'], FP=r.get('FP', r['HT']), **v, p=round(m['win_a'], 3),
               surprise=round(m.get('surprise_rate', 0), 2), death=round(m['a_death_any'], 2),
               stall=round(m['timeout'], 3), pins=round(m['pins'], 2))
    if name in F.SURPRISERS:
        hd = RT.run(name, v, 800, h + 102, amb=False)
        out.update(head=round(hd['win_a'], 3), death_head=round(hd['a_death_any'], 2))
    out['solo'] = round(RT.run(name, v, 600, h + 103, amb=False, kp=1)['win_a'], 3)
    if name in ROCKS:
        random.seed(h + 104)
        out['rocks'] = round(GG.run([GG.pc6('rock')] * kp, [F.mk(name, **v)], n=600, max_rounds=200)['win_a'], 3)
    return out
if __name__ == '__main__':
    names = sorted(PICK, key=lambda n: -F.MATCH[F.R[n]['tier']][0])
    res = []
    with Pool(2) as p:
        for o in p.imap_unordered(job, names):
            res.append(o); print(json.dumps(o), flush=True)
    json.dump(res, open('final.json', 'w'), indent=1)
