"""Adult vs yearling striped hyena: try to give the adult at least the yearling's HP."""
import json, sys
import sand_final  # sets up state
import sand_tune2 as T, roster_final as F, erg_trail as E
from multiprocessing import Pool
S = json.load(open('sand_final.json'))
def v_of(n, **u):
    o = S[n]; v = {k: o[k] for k in ('ST','SST','LST','HT','ATH','FORT','FP','HP','dmg')}; v.update(u)
    nd, ad = E.thrust(v['SST']); n0, a0 = E.thrust(o['SST']); mod = o['dmg'][1] - a0 + 4*(o['dmg'][0]-n0); ad += mod
    while ad >= 4: nd += 1; ad -= 4
    v['dmg'] = [nd, ad, o['dmg'][2]]; v['ST'] = v['SST']; return v
JOBS = [('Striped hyena (yearling)', 'Apex', dict(HP=7)), ('Striped hyena (yearling)', 'Apex', dict(HP=8)),
        ('Striped hyena (yearling)', 'Apex', dict(HP=7, LST=6)),
        ('Striped hyena', 'Boss', dict(HP=9, SST=7)), ('Striped hyena', 'Boss', dict(HP=9)), ('Striped hyena', 'Boss', dict(HP=10, SST=7, LST=9)),
        ('Striped hyena', 'Boss', dict(HP=9, LST=9))]
def job(j):
    n, t, u = j; F.R[n]['tier'] = t; v = v_of(n, **u)
    m = T.run(n, v, 1000, T.seed(n, repr(u)))
    return n, u, v['LST'], v['SST'], v['HP'], v['dmg'], round(m['win_a'], 3), round(m['a_death_any'], 2)
if __name__ == '__main__':
    with Pool(2) as p:
        for r in p.imap_unordered(job, JOBS): print(r, flush=True)
