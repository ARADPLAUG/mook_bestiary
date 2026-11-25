"""Older young must not have less HP than their younger stage."""
import json, sys
import sand_final
import sand_tune2 as T, roster_final as F
from hyena_check import v_of
from multiprocessing import Pool
JOBS = [('Camel calf', 'Standard', dict(HP=6)), ('Camel calf', 'Standard', dict(HP=6, LST=5)), ('Camel calf', 'Standard', dict(HP=7)),
        ('Camel calf', 'Standard', dict(HP=6, SST=3)),
        ('Feral donkey foal', 'Standard', dict(HP=5)), ('Feral donkey foal', 'Standard', dict(HP=6)), ('Feral donkey foal', 'Standard', dict(HP=5, SST=8))]
def job(j):
    n, t, u = j; F.R[n]['tier'] = t; v = v_of(n, **u)
    m = T.run(n, v, 1000, T.seed(n, 'yc', repr(u)))
    return n, u, v['LST'], v['SST'], v['HP'], v['dmg'], round(m['win_a'], 3)
if __name__ == '__main__':
    with Pool(2) as p:
        for r in p.imap_unordered(job, JOBS): print(r, flush=True)
