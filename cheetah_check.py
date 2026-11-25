import sand_final
import sand_tune2 as T, roster_final as F
from multiprocessing import Pool
n = 'Cheetah'
J = [(0, 0, 0, 0), (1, 0, -1, -1), (1, 0, 0, 0), (1, 0, -1, 0), (0, 0, 0, -1), (0, 1, 0, 0)]
def job(c):
    F.R[n]['tier'] = 'Boss'; v = T.variant(n, *c)
    m = T.run(n, v, 1000, T.seed(n, 'cc', c))
    return c, v['LST'], v['SST'], v['HP'], v['dmg'], round(m['win_a'], 3)
if __name__ == '__main__':
    with Pool(2) as p:
        for r in p.imap_unordered(job, J): print(r, flush=True)
