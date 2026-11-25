import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import level1 as L, draft2 as D2
from multiprocessing import Pool
A, F_, T = 'Addax calf (newborn)', 'Dorcas fawn', 'Spurred tortoise (young)'
V = [(A, 'sm2', dict(SM=-2, LST=3)), (F_, 'sm3', dict(SM=-3)), (T, 'sm3', dict(SM=-3, LST=7, HP=8)),
     (T, 'sm3hp6', dict(SM=-3, LST=7, HP=6))]
def go(n, k, ch, blind):
    L.register({n: dict(D2.D[n], **ch)}); return n, k, blind, L.run((n,), 600, blind, k)
if __name__ == '__main__':
    jobs = [(n, k, ch, False) for n, k, ch in V] + [(F_, 'sm3', V[1][2], True)]
    with Pool(2) as p:
        for r in p.starmap(go, jobs): print(r)
