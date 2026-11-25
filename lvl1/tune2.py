import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys, json; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import level1 as L, l1final as FN
from multiprocessing import Pool
H, F_, B, S = 'Cape hare', 'Dorcas gazelle fawn (weeks old)', 'Arabian bustard', 'Diadem snake'
V = [(H, 'sk5', dict(skill=5)), (H, 'hp2', dict(HP=2)), (H, 'cow8', dict(cow=8)),
     (F_, 'newborn', dict(CO=6, HP=2, FP=4, ATH=8, FORT=9, move=8, speed=3.75, dodge=6, skill=6, LST=2, SST=3)),
     (F_, 'sk6', dict(skill=6)),
     (B, 'male', dict(SST=7, LST=6, HP=7)), (B, 'male_sk8', dict(SST=7, LST=6, HP=7, skill=8)),
     (S, 'sk9', dict(skill=9)), (S, 'sk9hp5', dict(skill=9, HP=5)), (S, 'hp6', dict(HP=6))]
def go(n, k, ch):
    d = dict(FN.FINAL[n], **ch)
    if d.get('stealth') is not None: d['stealth'] = d['stealth'] - d['SM']
    L.register({n: d}); return n, k, L.run((n,), 1000, True, 't2' + k)['win']
if __name__ == '__main__':
    with Pool(2) as p:
        for r in p.starmap(go, V): print(r, flush=True)
