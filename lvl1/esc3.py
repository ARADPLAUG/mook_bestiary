"""Addax cow with one or two newborn calves as escorts, current roster and rules."""
import sys, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import autotune as A
from multiprocessing import Pool
def go(k):
    A._init('lvl1/level1.py', False)
    R = json.load(open(os.path.join(ROOT, 'lvl1/level1_roster.json')))
    for n, d in R.items(): A.L.register({n: d})
    names = ('Addax cow',) + ('Addax calf (newborn)',) * k
    r = A.L.run(names, 3000, False, 'esc3'); return k, r['win'], r['death']
if __name__ == '__main__':
    with Pool(2) as p:
        for r in p.map(go, (1, 2)): print(r)
