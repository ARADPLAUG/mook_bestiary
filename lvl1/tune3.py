import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import level1 as L, l1final as FN
from multiprocessing import Pool
B = 'Arabian bustard'
V = [('a', dict(SST=8, LST=6, HP=8, skill=8)), ('b', dict(SST=7, LST=6, HP=8, skill=8, cow=12)),
     ('c', dict(SST=8, LST=7, HP=9, skill=8))]
def go(k, ch):
    d = dict(FN.FINAL[B], **ch); d['stealth'] = d['stealth'] - d['SM']
    L.register({B: d}); return k, L.run((B,), 1000, True, 't3' + k)['win']
if __name__ == '__main__':
    with Pool(2) as p:
        for r in p.starmap(go, V): print(r, flush=True)
