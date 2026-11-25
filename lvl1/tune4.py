import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys, json; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import roster2 as R2
from multiprocessing import Pool
V = [('Addax calf (hours old)', 'a', dict(skill=3, move=2, LST=1)), ('Addax calf (hours old)', 'b', dict(skill=3, CO=3, HP=1)),
     ('Dorcas gazelle doe', 'sk10', dict(skill=10)), ('Dorcas gazelle doe', 'hp7', dict(HP=7, SST=7)),
     ('Dorcas gazelle buck', 'hp8', dict(HP=8, SST=8)), ('Dorcas gazelle buck', 'sk11', dict(skill=11, HP=8)),
     ('Spurred tortoise (adult)', 'hp16', dict(HP=16)), ('Spurred tortoise (adult)', 'sk6', dict(skill=6)),
     ('Spurred tortoise (half-grown)', 'hp7', dict(HP=7)), ('Spurred tortoise (half-grown)', 'sk4', dict(skill=4))]
def go(n, k, ch):
    r = R2.run1(n, dict(R2.R[n], **ch), 1500, 't4' + k); return n, k, r['win'], R2.implied(r['win'])
if __name__ == '__main__':
    with Pool(2) as p:
        for n, k, w, b in p.starmap(go, V): print(f"{n:32} {k:5} {w:.3f} implied {b:.2f}", flush=True)
