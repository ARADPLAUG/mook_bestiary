import os as _os, sys, json
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import level1 as L, play_model as P
from multiprocessing import Pool
F = json.load(open(_os.path.join(_HERE, 'level1_roster.json')))
def esc(k):
    P.FOOTING_ON = False
    for n in F: L.register({n: F[n]})
    return k, L.run(('Addax cow',) + ('Addax calf (newborn)',) * k, 3000, False, 'in3esc')
if __name__ == '__main__':
    with Pool(2) as p:
        for k, r in p.map(esc, (1, 2)): print(k, r['win'], r['death'])
