import random, sys, ast
from multiprocessing import Pool
import gurps_grap as GG
from tune9 import ROSTER
from tune7 import v, MR
R = {s['name']: s for s, t, _ in ROSTER}
BASE = {'fawn': R['Gazelle fawn'], 'kid': R['Goat kid (strayed)'], 'dabb': v('Dabb lizard (adult)', 'Dabb lizard')}
def f(a):
    key, ST, hpx, kw, kp, ke = a; s = {**BASE[key], **kw}
    random.seed(ST * 53 + hpx * 7 + len(str(kw)) + kp); t = GG.build7(s, ST, hpx)
    r = GG.run([GG.pc6()] * kp, [t] * ke, n=900, max_rounds=MR)
    return key, kw, ST, t.HP, f"{t.dice}d{t.add:+d}", t.skill, t.dodge, f"{kp}v{ke}", round(r['win_a'], 3), round(r['timeout'], 2)
if __name__ == '__main__':
    with Pool(2) as p:
        for x in p.imap(f, ast.literal_eval(sys.argv[1])): print(x, flush=True)
