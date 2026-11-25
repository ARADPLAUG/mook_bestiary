import random, itertools, json
from multiprocessing import Pool
import gurps_grap as GG
def mk(ST, CO, SM, HP, cow):
    return dict(name='w', ST=ST, hp=HP - ST, CO=CO, PR=6, IN=3, AR=0, CH=3, HT=12, sk=0, dmg=0, dt='cr',
                DR=0, SM=SM, move=8, CR=False, HPT=False, cow=cow, vis=12)
def f(p):
    random.seed(hash(p) % 10**6); t = GG.build7(mk(*p), p[0])
    r = GG.run([GG.pc6()], [t, t], n=200, max_rounds=200)
    return p, round(r['win_a'], 2), round(r['timeout'], 2)
if __name__ == '__main__':
    grid = list(itertools.product((3, 4, 5), (6, 7, 8), (-2, -1, 0), (2, 3, 4, 6), (6, 9)))
    with Pool(2) as pool: res = pool.map(f, grid)
    json.dump(res, open('weak_map.json', 'w'))
    ok = [r for r in res if 0.4 <= r[1] <= 0.6 and r[2] < 0.05]
    print(len(ok), 'configs in 40-60%:')
    for r in sorted(ok): print(r)
