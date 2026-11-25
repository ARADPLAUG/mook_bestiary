import random, sys, ast
from multiprocessing import Pool
import gurps_grap as GG
from tune9 import ROSTER, MATCH
from tune7 import MR
R = {s['name']: s for s, t, _ in ROSTER}
def f(a):
    name, tier, ST, hpx, kw = a; s = {**R[name], **kw}; kp, ke, _ = MATCH[tier]
    random.seed(ST * 41 + hpx * 13 + len(str(kw))); t = GG.build7(s, ST, hpx)
    r = GG.run([GG.pc6()] * kp, [t] * ke, n=1200, max_rounds=MR)
    return name, tier, kw, ST, t.HP, f"{t.dice}d{t.add:+d}", round(r['win_a'], 3), round(r['timeout'], 2)
if __name__ == '__main__':
    with Pool(2) as p:
        for x in p.imap(f, ast.literal_eval(sys.argv[1])): print(x, flush=True)
