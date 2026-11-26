"""Level 1 under the revised IN 3 tactics (GM, 2026-11-26): re-run the roster, or variants.
usage: in3_run.py                 whole roster (walked in, plus seen for hiders)
       in3_run.py tune FILE.json   variants: [[name, tag, {changes}], ...]"""
import os as _os, sys, json
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import roster2 as R2, level1 as L, play_model as P
from multiprocessing import Pool
F = json.load(open(_os.path.join(_HERE, 'level1_roster.json')))
BIG = ('Addax cow', 'Dorcas gazelle buck', 'Addax (yearling)')
def walked(n, ch={}, tag='in3'):
    P.FOOTING_ON = False; r = R2.run1(n, dict(F[n], **ch), 3000 if n in BIG else 1500, tag); return n, tag, 'walked', r
def seen(n, ch={}, tag='in3seen'):
    P.FOOTING_ON = False; d = dict(F[n], **ch); d.pop('stealth'); L.register({n: d}); return n, tag, 'seen', L.run((n,), 1500, False, tag)
def show(n, tag, kind, r):
    b = R2.implied(r['win'])
    print(f"{n:32} {tag:10} {kind:6} win {r['win']:.3f} death {r['death']:.3f} surp {r['surprised']:.2f} rounds {r['rounds']:5.1f} implied {b:5.2f} -> {R2.nearest(b)}", flush=True)
if __name__ == '__main__':
    with Pool(2) as p:
        if len(sys.argv) > 2 and sys.argv[1] == 'tune':
            V = json.load(open(sys.argv[2]))
            jobs = [p.apply_async(walked, (n, ch, 'in3' + k)) for n, k, ch in V]
        else:
            jobs = [p.apply_async(walked, (n,)) for n in F] + [p.apply_async(seen, (n,)) for n in F if F[n].get('stealth')]
        res = [j.get() for j in jobs]
    for r in res: show(*r)
    if len(sys.argv) == 1:
        json.dump({f"{n}|{k}": r for n, t, k, r in res}, open(_os.path.join(_HERE, 'in3_run.json'), 'w'), indent=1)
