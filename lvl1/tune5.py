import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import roster2 as R2
from multiprocessing import Pool
V = [('Addax calf (hours old)', 'in2', dict(IN=2)), ('Addax calf (hours old)', 'in2sk3', dict(IN=2, skill=3)),
     ('Addax calf (hours old)', 'in2sk3hp2', dict(IN=2, skill=3, CO=3)), ('Addax calf (newborn)', 'in2', dict(IN=2))]
def go(n, k, ch):
    r = R2.run1(n, dict(R2.R[n], **ch), 1500, 't5' + k); return n, k, r['win'], R2.implied(r['win'])
if __name__ == '__main__':
    with Pool(2) as p:
        for n, k, w, b in p.starmap(go, V): print(f"{n:32} {k:9} {w:.3f} implied {b:.2f}", flush=True)
