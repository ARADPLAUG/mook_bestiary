import os as _os, sys, json
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import roster2 as R2, nofoot as NF, play_model as P
from multiprocessing import Pool
V = [('Addax calf (newborn)', 'cow9sk6', dict(cow=9, skill=6)), ('Addax calf (newborn)', 'cow9', dict(cow=9)),
     ('Addax calf (weeks old)', 'sk7', dict(skill=7, SST=6)), ('Addax calf (weeks old)', 'sk8', dict(skill=8, SST=6)),
     ('Addax calf (months old)', 'sk9', dict(skill=9)), ('Addax calf (months old)', 'sk9hp7', dict(skill=9, HP=7)),
     ('Dorcas gazelle fawn (newborn)', 'sk5', dict(skill=5)), ('Cape hare', 'sk5', dict(skill=5)),
     ('Addax (yearling)', 'd2', dict(dmg=[1, -2, 'imp'])), ('Addax (yearling)', 'sk10', dict(skill=10)),
     ('Dorcas gazelle buck', 'hp9', dict(HP=9)), ('Addax cow', 'sk10', dict(skill=10)), ('Addax cow', 'sk10hp13', dict(skill=10, HP=13))]
def go(n, k, ch):
    P.FOOTING_ON = False
    nn = 3000 if n in ('Addax cow', 'Dorcas gazelle buck', 'Addax (yearling)') else 1500
    r = R2.run1(n, dict(NF.F[n], **ch), nn, 'nft' + k); return n, k, r['win'], r['death'], R2.implied(r['win'])
if __name__ == '__main__':
    with Pool(2) as p:
        for n, k, w, d, b in p.starmap(go, V): print(f"{n:32} {k:9} {w:.3f} death {d:.3f} implied {b:5.2f} -> {R2.nearest(b)}", flush=True)
