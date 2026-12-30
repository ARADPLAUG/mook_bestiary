"""Addax cow with one or two newborn calves, and the addax bull (beyond boss), by approach.py's rules."""
import sys, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'lvl1'))
import autotune as A
from multiprocessing import Pool
def go(k):
    A._init('lvl1/level1.py', False)
    if k == 'bull':
        import roster2
        d = dict(roster2.R['Addax bull'], cryptic=1); r = A.measure(('Addax bull', d, 3000, False))
        return k, r
    R = json.load(open(os.path.join(ROOT, 'lvl1/level1_roster.json')))
    c = dict(R['Addax calf (newborn)'], adapted=''); A.L.register({'Addax calf (newborn)': c})   # on the slope
    import techgrap; techgrap.PLAN = {'*': 'strike'}          # against several he strikes: holding one leaves him open to the rest
    r = A.measure_approach('Addax cow', R['Addax cow'], 3000, False, ('Addax cow',) + ('Addax calf (newborn)',) * k)
    return k, r
if __name__ == '__main__':
    with Pool(2) as p:
        for r in p.map(go, (1, 2, 'bull'), chunksize=1): print(r)
