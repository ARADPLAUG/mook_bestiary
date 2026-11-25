import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys, json; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import level1 as L, l1final as FN
from multiprocessing import Pool
def go(n):
    d = dict(FN.FINAL[n]); d['stealth'] = d['stealth'] - d['SM']   # his Vision 6 + SM vs Stealth == Vision 6 vs Stealth - SM
    L.register({n: d}); return n, L.run((n,), 1000, True, 'smsurp')
if __name__ == '__main__':
    names = [n for n in FN.FINAL if FN.FINAL[n].get('stealth')]
    with Pool(2) as p:
        for r in p.map(go, names): print(r)
