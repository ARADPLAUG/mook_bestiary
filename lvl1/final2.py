import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys, json; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import roster2 as R2, level1 as L
from multiprocessing import Pool
F = {n: dict(d) for n, d in R2.R.items() if n != 'Addax bull'}
F['Addax calf (hours old)'].update(IN=2, skill=3, CO=3)
F['Dorcas gazelle buck'].update(skill=11, HP=8)
F['Spurred tortoise (adult)'].update(skill=6)
def walked(n):
    r = R2.run1(n, F[n], 3000 if n == 'Addax cow' else 1500, 'fin'); return n, 'walked', r
def seen(n):
    d = dict(F[n]); d.pop('stealth'); L.register({n: d}); return n, 'seen', L.run((n,), 1500, False, 'finseen')
def escort(k):
    for n in F: L.register({n: F[n]})
    names = ('Addax cow',) + ('Addax calf (newborn)',) * k
    return 'cow+%d' % k, 'escort', L.run(names, 1500, False, 'esc')
if __name__ == '__main__':
    with Pool(2) as p:
        jobs = [p.apply_async(walked, (n,)) for n in F] + [p.apply_async(seen, (n,)) for n in F if F[n].get('stealth')] + \
               [p.apply_async(escort, (k,)) for k in (1, 2)]
        res = [j.get() for j in jobs]
    out = {}
    for n, kind, r in res:
        out.setdefault(n, {})[kind] = r
        print(f"{n:34} {kind:6} win {r['win']:.3f} death {r['death']:.3f} implied {R2.implied(r['win']):.2f}", flush=True)
    json.dump(dict(stats=F, res=out), open(_os.path.join(_HERE, 'final2.json'), 'w'), indent=1)
