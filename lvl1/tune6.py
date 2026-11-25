import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys, json; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import roster2 as R2
from multiprocessing import Pool
V = [('Addax (yearling)', 'sk8', dict(skill=8)), ('Addax (yearling)', 'd3', dict(dmg=[1, -3, 'imp'])),
     ('Addax cow', 'sk9', dict(skill=9)), ('Addax cow', 'dm1', dict(dmg=[1, -1, 'imp'])), ('Addax cow', 'sk9dm1', dict(skill=9, dmg=[1, -1, 'imp']))]
def go(n, k, ch):
    r = R2.run1(n, dict(R2.R[n], **ch), 3000, 't6' + k); return n, k, r['win'], r['death'], R2.implied(r['win'])
if __name__ == '__main__':
    with Pool(2) as p:
        for n, k, w, d, b in p.starmap(go, V): print(f"{n:20} {k:7} {w:.3f} death {d:.3f} implied {b:.2f}", flush=True)
