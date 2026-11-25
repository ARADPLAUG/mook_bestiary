"""Level 1 roster v2 (no bad footing): final stats, saved to level1_roster.json, plus the few runs still missing."""
import os as _os, sys, json
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import roster2 as R2, nofoot as NF, level1 as L, play_model as P
from multiprocessing import Pool
F = {n: dict(d) for n, d in NF.F.items()}
F['Addax calf (newborn)'].update(cow=9, skill=6)
F['Addax calf (weeks old)'].update(skill=8, SST=6)
F['Addax calf (months old)'].update(skill=9)
F['Cape hare'].update(skill=5)
F['Addax (yearling)'].update(skill=10)
F['Addax cow'].update(skill=10)
def seen(n):
    P.FOOTING_ON = False; d = dict(F[n]); d.pop('stealth'); L.register({n: d}); return n, L.run((n,), 1500, False, 'nfseen2')
def escort(k):
    P.FOOTING_ON = False
    for n in F: L.register({n: F[n]})
    return 'cow+%d' % k, L.run(('Addax cow',) + ('Addax calf (newborn)',) * k, 3000, False, 'nfesc2')
if __name__ == '__main__':
    json.dump(F, open(_os.path.join(_HERE, 'level1_roster.json'), 'w'), indent=1)
    with Pool(2) as p:
        a = p.apply_async(seen, ('Cape hare',)); b = [p.apply_async(escort, (k,)) for k in (1, 2)]
        for r in [a.get()] + [x.get() for x in b]: print(r[0], r[1]['win'], r[1]['death'])
