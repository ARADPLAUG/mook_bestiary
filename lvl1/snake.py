import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import level1 as L, draft2 as D2
from multiprocessing import Pool
V = {'sk8': dict(skill=8), 'sk7': dict(skill=7), 'sk8hp3': dict(skill=8, HP=3)}
def go(k, blind):
    d = dict(D2.D['Diadem snake'], adapted='TA', stealth=9, **V[k]); L.register({'Diadem snake': d})
    return k, blind, L.run(('Diadem snake',), 600, blind, k)
if __name__ == '__main__':
    with Pool(2) as p:
        for r in p.starmap(go, [(k, b) for k in V for b in (False, True)]): print(r)
