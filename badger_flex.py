import random, sys
from multiprocessing import Pool
import gurps_grap as GG
from tune9 import ROSTER
S = [x for x, t, _ in ROSTER if x['name'] == 'Honey badger'][0]
_orig = GG.target_side
def ts(target, kind, holder):
    v = _orig(target, kind, holder)
    return v + getattr(target.t, 'break_bonus', 0) if kind == 'break' else v
GG.target_side = ts
def f(a):
    ST, hpx, kp, n = a; random.seed(ST * 7 + kp + hpx); t = GG.build7(S, ST, hpx); t.break_bonus = 3
    r = GG.run([GG.pc6()] * kp, [t], n=n, max_rounds=200)
    return ST, t.HP, kp, round(r['win_a'], 3), round(r['a_death_any'], 2), round(r['timeout'], 2)
if __name__ == '__main__':
    jobs = eval(sys.argv[1])
    with Pool(2) as p:
        for x in p.imap(f, jobs): print(x, flush=True)
