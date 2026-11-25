import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys, json; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import level1 as L, draft2 as D2
from multiprocessing import Pool
A, F_, B, T, S, H = ('Addax calf (newborn)', 'Dorcas gazelle fawn (weeks old)', 'Arabian bustard',
                     'Spurred tortoise (half-grown)', 'Diadem snake', 'Cape hare')
d = D2.D
FINAL = {A: dict(d['Addax calf (newborn)'], SM=-2, LST=3), F_: dict(d['Dorcas fawn'], SM=-3),
         B: d['Arabian bustard'], H: d['Cape hare'],
         T: dict(d['Spurred tortoise (young)'], SM=-3, LST=7, HP=8),
         S: dict(d['Diadem snake'], adapted='TA', stealth=9, skill=8)}
L.register(FINAL)
JOBS = [((n,), False) for n in FINAL] + [((n,), True) for n in FINAL if FINAL[n].get('stealth')] + [
        ((A, A), False), ((A, A, A), False), ((F_, F_), False), ((F_, F_), True), ((A, F_), False),
        ((B, A), False), ((H, F_), False), ((H, F_), True), ((H, H), False), ((H, H), True), ((B, B), False),
        ((S, H), False), ((S, H), True)]
def go(names, blind): return list(names), blind, L.run(names, 1000 if len(names) == 1 else 600, blind, 'final')
if __name__ == '__main__':
    with Pool(2) as p: res = p.starmap(go, JOBS)
    for r in res: print(('BLIND ' if r[1] else 'head  ') + ' + '.join(r[0]), r[2])
    json.dump(dict(final=FINAL, res=res), open(_os.path.join(_HERE, 'final.json'), 'w'), indent=1)
