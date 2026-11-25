import random, itertools, json
from multiprocessing import Pool
import gurps_grap as GG
def mk(ST, CO, SM, hp, dt, cow, IN):
    return dict(name=f'w{ST}{CO}{SM}{hp}{dt}{cow}{IN}', ST=ST, hp=hp, CO=CO, PR=6, IN=IN, AR=0, CH=1, HT=11,
                sk=0, dmg=0, dt=dt, DR=0, SM=SM, move=6, CR=False, HPT=False, cow=cow, vis=11)
def f(p):
    s = mk(*p); random.seed(hash(p) % 10**6); t = GG.build7(s, p[0])
    r = GG.run([GG.pc6()], [t, t], n=250, max_rounds=200)
    return p, round(r['win_a'], 2), round(r['timeout'], 2), round(r['fled_b'], 2), round(r['pins'], 2)
if __name__ == '__main__':
    grid = [(ST, CO, SM, hp, dt, cow, IN) for ST in (2, 3, 4) for CO in (6, 8, 10) for SM in (-1, -2, -3)
            for hp in (-1, 1) for dt in ('cr', 'cut') for cow in (6, 9) for IN in (1,)]
    with Pool(2) as pool:
        res = pool.map(f, grid)
    json.dump(res, open('weak_search.json', 'w'))
    good = sorted([r for r in res if r[2] < 0.05], key=lambda r: abs(r[1] - 0.5))
    for r in good[:25]: print(r)
    print('max win (no stalemate):', max((r for r in res if r[2] < 0.05), key=lambda r: r[1]))
