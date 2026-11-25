"""Re-size hiders so their surprise-counted odds are 50% at their tier matchup."""
import random, json, sys, ast
from multiprocessing import Pool
import gurps_grap as GG
from tune9 import ROSTER as R9
from tune7 import v
from std8 import EGDABB
from push10 import BASE
H = {s['name']: s for s, t, _ in R9}
SP = {'Houbara bustard': ({**H['Houbara bustard'], 'CO': 6}, (1, 2), 9),
      'Dabb lizard': ({**BASE['dabb'], 'name': 'Dabb lizard', 'CO': 7}, (1, 1), 9),
      'Egyptian dabb': (EGDABB, (1, 1), 9),
      'Ostrich chick': (v('Ostrich chick'), (2, 1), 6)}
def f(a):
    name, ST, hpx, kw, n = a; s0, (kp, ke), st = SP[name]; kw = dict(kw); st = kw.pop('stealth', st); s = {**s0, **kw}
    random.seed(ST * 101 + hpx * 7 + len(str(kw)) + n); t = GG.build7(s, ST, hpx); t.stealth = st
    r = GG.run([GG.pc6()] * kp, [t] * ke, n=n, max_rounds=200, ambush='B')
    out = dict(name=name, kw=kw, ST=ST, HP=t.HP, dmg=[t.dice, t.add, t.dtype], skill=t.skill, dodge=t.dodge,
               speed=t.speed, amb=round(r['win_a'], 3), surp=round(r['surprise_rate'], 2), stal=round(r['timeout'], 2))
    if n >= 1500:
        b = GG.run([GG.pc6()] * kp, [t] * ke, n=1000, max_rounds=200)
        so = GG.run([GG.pc6()], [t], n=800, max_rounds=200)
        out.update(base=round(b['win_a'], 3), solo=round(so['win_a'], 3), death=round(r['a_death_any'], 2))
    return out
if __name__ == '__main__':
    jobs = ast.literal_eval(sys.argv[1])
    with Pool(2) as p:
        for x in p.imap(f, jobs): print(json.dumps(x), flush=True)
