"""Between-tier and Beyond-table variants under the final code."""
import json, random
from multiprocessing import Pool
import retune as RT, roster_final as F, gurps_grap as GG
import fp_rule  # noqa
def run(name, ST, k, ke, amb, n=600):
    v = RT.variant(name, ST, 0)
    random.seed(hash((name, ST, k)) % 10**5)
    r = GG.run([GG.pc6()] * k, [F.mk(name, **v)] * ke, n=n, max_rounds=200, ambush='B' if amb else None)
    return dict(name=name, ST=ST, HP=v['HP'], dmg=v['dmg'], k=k, ke=ke, p=round(r['win_a'], 3),
                death=round(r['a_death_any'], 2))
JOBS = [('Dabb lizard', 2, 1, 2, True), ('Caracal', 2, 2, 1, True),
        ('Erg lioness', 21, 8, 1, True), ('Erg lioness', 21, 16, 1, True), ('Erg lioness', 26, 16, 1, True),
        ('Desert leopard', 18, 8, 1, True), ('Desert leopard', 18, 16, 1, True)]
def job(a): return run(*a)
if __name__ == '__main__':
    with Pool(2) as p:
        res = list(p.imap_unordered(job, JOBS))
    for r in res: print(json.dumps(r))
    json.dump(res, open('extras.json', 'w'), indent=1)
