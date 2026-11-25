import random, sys, ast
from multiprocessing import Pool
import gurps_grap as GG
from tune9 import ROSTER, MATCH
from tune7 import MR
R = {s['name']: (s, t) for s, t, _ in ROSTER}
def f(a):
    name, ST, hpx, kw = a; s0, tier = R[name]; s = {**s0, **kw}; kp, ke, _ = MATCH[tier]
    random.seed(ST * 37 + hpx * 11 + len(name) + len(str(kw))); t = GG.build7(s, ST, hpx)
    r = GG.run([GG.pc6()] * kp, [t] * ke, n=1200, max_rounds=MR)
    return name, kw, ST, t.HP, f"{t.dice}d{t.add:+d}", round(r['win_a'], 3), round(r['timeout'], 2)
if __name__ == '__main__':
    jobs = ast.literal_eval(sys.argv[1])
    with Pool(2) as p:
        for x in p.imap(f, jobs): print(x, flush=True)
