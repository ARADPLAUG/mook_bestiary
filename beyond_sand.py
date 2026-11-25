import json, random, zlib
from multiprocessing import Pool
import roster_final as F, gurps_grap as GG, fp_rule, footing
from split_tune import variant
seed = lambda *a: zlib.crc32(repr(a).encode()) % 10**6
def job(a):
    name, k, amb, n = a
    footing.FOOTING = True; fp_rule.ESTIMATE_FEVERISH = False
    t = F.mk(name, **variant(name)); t.sand = name in footing.ADAPTED
    random.seed(seed(name, k, 'sand'))
    if k == 1:
        return dict(name=name, k=1, solo=round(GG.run([GG.pc6()], [t], n=400, max_rounds=200)['win_a'], 3))
    r = GG.run([GG.pc6()] * k, [t], n=n, max_rounds=200, ambush='B' if amb else None)
    o = dict(name=name, k=k, p=round(r['win_a'], 3), surprise=round(r.get('surprise_rate', 0), 2), death=round(r['a_death_any'], 2))
    if amb and k in (4, 8):
        random.seed(seed(name, k, 'h')); o['head'] = round(GG.run([GG.pc6()] * k, [t], n=400, max_rounds=200)['win_a'], 3)
    return o
JOBS = [('Crested porcupine', 8, False, 600), ('Crested porcupine', 16, False, 600)]
for n, k0 in [('Desert leopard (young)', 4), ('Desert leopard', 8), ('Erg lioness', 8)]:
    JOBS += [(n, k0, True, 600)] + [(n, k, True, 300) for k in (8, 12, 16, 20, 24, 32) if k != k0] + [(n, 1, False, 400)]
if __name__ == '__main__':
    with Pool(2) as p: res = list(p.imap_unordered(job, JOBS))
    for r in res: print(json.dumps(r))
    json.dump(res, open('beyond_sand.json', 'w'), indent=1)
