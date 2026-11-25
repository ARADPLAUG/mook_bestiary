"""Beyond-Boss rows for the ambush table and the Beyond table, under the final code."""
import json, random
from multiprocessing import Pool
import roster_final as F, gurps_grap as GG
import fp_rule  # noqa
JOBS = [('Desert leopard (young)', 4, True), ('Desert leopard', 8, True), ('Erg lioness', 8, True),
        ('Crested porcupine', 16, False), ('Desert leopard (young)', 8, True), ('Desert leopard', 16, True),
        ('Erg lioness', 16, True)]
def job(a):
    name, k, amb = a
    random.seed(hash(a) % 10**5)
    r = GG.run([GG.pc6()] * k, [F.mk(name)], n=600, max_rounds=200, ambush='B' if amb else None)
    out = dict(name=name, k=k, p=round(r['win_a'], 3), surprise=round(r.get('surprise_rate', 0), 2),
               death=round(r['a_death_any'], 2))
    if amb:
        h = GG.run([GG.pc6()] * k, [F.mk(name)], n=400, max_rounds=200)
        out.update(head=round(h['win_a'], 3), death_head=round(h['a_death_any'], 2))
    return out
if __name__ == '__main__':
    with Pool(2) as p:
        res = list(p.imap_unordered(job, JOBS))
    for r in res: print(json.dumps(r))
    json.dump(res, open('beyond2.json', 'w'), indent=1)
