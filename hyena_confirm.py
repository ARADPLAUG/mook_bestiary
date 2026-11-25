import json
import sand_final
import sand_tune2 as T, roster_final as F
from hyena_check import v_of
from multiprocessing import Pool
CH = [('Striped hyena (yearling)', 'Apex', dict(HP=7)), ('Striped hyena', 'Boss', dict(HP=9, SST=7)), ('Striped hyena', 'Boss', dict(HP=9, LST=9))]
def job(j):
    n, t, u = j; F.R[n]['tier'] = t; v = v_of(n, **u)
    m = T.run(n, v, 1500, T.seed(n, 'confirm', repr(u)))
    o = dict(name=n, tier=t, u=u, **v, p=round(m['win_a'], 3), death=round(m['a_death_any'], 2), stall=round(m['timeout'], 3))
    o['solo'] = round(T.run(n, v, 600, T.seed(n, 'solo', repr(u)), amb=False, kp=1)['win_a'], 3)
    o['firm'] = round(T.run(n, v, 800, T.seed(n, 'firm', repr(u)), sand=False)['win_a'], 3)
    return o
if __name__ == '__main__':
    with Pool(2) as p: res = list(p.imap_unordered(job, CH))
    for r in res: print(r)
    json.dump(res, open('hyena_confirm.json', 'w'), indent=1)
