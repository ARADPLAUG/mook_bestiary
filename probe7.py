import random, json, sys
from multiprocessing import Pool
import gurps_grap as GG, erg_trail as E
from tune7 import ROSTER, MATCH, MR, by, v
R = {s['name']: (s, t) for s, t, _ in ROSTER}
R['Dabb lizard (young)'] = (v('Dabb lizard (young)'), 'Weak*')
def f(a):
    name, ST, hpx = a; s, tier = R[name]
    kp, ke, _ = MATCH[tier]; random.seed(ST * 13 + hpx * 7 + len(name))
    t = E.build(s, ST, hpx)
    r = GG.run([GG.pc6()] * kp, [t] * ke, n=1500, max_rounds=MR)
    return name, tier, ST, t.HP, round(r['win_a'], 3)
import ast
jobs = ast.literal_eval(sys.argv[1])
with Pool(2) as p:
    for x in p.imap(f, jobs): print(x, flush=True)
