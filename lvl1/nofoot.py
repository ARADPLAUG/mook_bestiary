"""Level 1 without bad footing (GM, 2026-11-25): the roster as published, re-run."""
import os as _os, sys, json
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import roster2 as R2, level1 as L, play_model as P
from multiprocessing import Pool
F = {n: dict(d) for n, d in R2.R.items() if n != 'Addax bull'}
F['Addax calf (hours old)'].update(IN=2, skill=3, CO=3)
F['Dorcas gazelle buck'].update(skill=11, HP=8)
F['Spurred tortoise (adult)'].update(skill=6)
F['Addax (yearling)'].update(dmg=[1, -3, 'imp'])
F['Addax cow'].update(skill=9)
def walked(n, d=None, tag='nf'):
    P.FOOTING_ON = False; r = R2.run1(n, d or F[n], 3000 if n == 'Addax cow' else 1500, tag); return n, 'walked', r
def seen(n):
    P.FOOTING_ON = False; d = dict(F[n]); d.pop('stealth'); L.register({n: d}); return n, 'seen', L.run((n,), 1500, False, 'nfseen')
def escort(k):
    P.FOOTING_ON = False
    for n in F: L.register({n: F[n]})
    return 'cow+%d' % k, 'escort', L.run(('Addax cow',) + ('Addax calf (newborn)',) * k, 3000, False, 'nfesc')
if __name__ == '__main__':
    json.dump(F, open(_os.path.join(_HERE, 'level1_roster_v1.json'), 'w'), indent=1)
    with Pool(2) as p:
        jobs = [p.apply_async(walked, (n,)) for n in F] + [p.apply_async(seen, (n,)) for n in F if F[n].get('stealth')]
        res = [j.get() for j in jobs]
    out = {}
    for n, kind, r in res:
        out.setdefault(n, {})[kind] = r; b = R2.implied(r['win'])
        print(f"{n:34} {kind:6} win {r['win']:.3f} death {r['death']:.3f} surp {r['surprised']:.2f} implied {b:5.2f} -> {R2.nearest(b)}", flush=True)
    json.dump(out, open(_os.path.join(_HERE, 'nofoot.json'), 'w'), indent=1)
