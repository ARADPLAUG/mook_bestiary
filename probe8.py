import random, sys, ast
from multiprocessing import Pool
import gurps_grap as GG
from tune8 import ROSTER
from tune7 import MATCH, MR
R = {s['name']: s for s, t, _ in ROSTER}
def f(a):
    name, tier, ST, hpx, kw = a; s = {**R[name], **kw}; kp, ke, _ = MATCH[tier]
    random.seed(ST * 31 + hpx * 7 + len(name) + len(kw)); t = GG.build7(s, ST, hpx)
    r = GG.run([GG.pc6()] * kp, [t] * ke, n=1500, max_rounds=MR)
    return name, tier, kw, ST, t.HP, f"{t.dice}d{t.add:+d}", round(r['win_a'], 3)
if __name__ == '__main__':
    jobs = ast.literal_eval(sys.argv[1])
    with Pool(2) as p:
        for x in p.imap(f, jobs): print(x, flush=True)
