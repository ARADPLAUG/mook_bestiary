import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import roster2 as R2, level1 as L
from multiprocessing import Pool
def go(k):
    for n, d in R2.R.items(): L.register({n: d})
    L.register({'Addax cow': dict(R2.R['Addax cow'], skill=9)})
    names = ('Addax cow',) + ('Addax calf (newborn)',) * k
    r = L.run(names, 3000, False, 'esc2'); return k, r['win'], r['death']
if __name__ == '__main__':
    with Pool(2) as p:
        for r in p.map(go, (1, 2)): print(r)
