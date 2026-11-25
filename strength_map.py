import random, erg_trail as E, gurps_sim3 as S
from multiprocessing import Pool
def row(sp):
    random.seed(5)
    out = []
    for ST in sorted({sp['st'][0], sp['ST'], sp['st'][1]}):
        t = E.build(sp, ST)
        r = {'2v1 (Weak test)': S.run([E.puddle()], [t, t], n=300)['win_a']}
        for n in (1, 2, 4, 8):
            r[f'{n}P'] = S.run([E.puddle()] * n, [t], n=300 if n < 8 else 150)['win_a']
        out.append((ST, r))
    return sp['name'], out
if __name__ == '__main__':
    with Pool(2) as p:
        for name, out in p.map(row, E.SPECIES):
            for ST, r in out:
                print(f"{name:24s} ST{ST:2d}  vs2:{r['2v1 (Weak test)']:.2f}  1P:{r['1P']:.2f}  2P:{r['2P']:.2f}  4P:{r['4P']:.2f}  8P:{r['8P']:.2f}", flush=True)
