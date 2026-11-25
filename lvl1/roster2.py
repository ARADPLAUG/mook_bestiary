import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
"""Sand Sea Bestiary, Level 1 candidates (anchor 5, exact budgets).  Hiders are run walked in,
with the animal's SM applied to his Vision in the surprise contest (Stealth - SM vs Vision 6)."""
import sys, json, math; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import level1 as L
from level1 import a
SHELL = {'skull': 1, 'face': 1, 'neck': 1, 'arm': 1, 'leg': 1, 'hand': 1, 'foot': 1, 'groin': 3}
SHELL2 = {'skull': 2, 'face': 2, 'neck': 2, 'arm': 2, 'leg': 2, 'hand': 2, 'foot': 2, 'groin': 4}
R = {
 # addax: an age ladder
 'Addax calf (hours old)': a(LST=2, SST=3, CO=4, PR=5, IN=3, CH=3, ATH=6, FORT=8, HP=2, FP=4, speed=3.0, move=3, dodge=6,
        vis=10, SM=-2, skill=4, dmg=[1, -5, 'cr'], cow=6, adapted='TA'),
 'Addax calf (newborn)': a(LST=3, SST=4, CO=5, PR=6, IN=3, CH=3, ATH=8, FORT=9, HP=3, FP=4, speed=3.25, move=6, dodge=6,
        vis=11, SM=-2, skill=5, dmg=[1, -5, 'cr'], cow=6, adapted='TA'),
 'Addax calf (weeks old)': a(LST=4, SST=5, CO=6, PR=6, IN=3, CH=3, ATH=9, FORT=10, HP=4, FP=8, speed=3.75, move=8, dodge=6,
        vis=11, SM=-1, skill=6, dmg=[1, -5, 'cr'], cow=9, adapted='TA'),
 'Addax calf (months old)': a(LST=6, SST=6, CO=8, PR=7, IN=3, CH=3, ATH=10, FORT=11, HP=6, FP=8, speed=4.25, move=10, dodge=7,
        vis=11, SM=-1, skill=8, dmg=[1, -3, 'cr'], cow=9, adapted='TA'),
 'Addax (yearling)': a(LST=9, SST=8, CO=9, PR=7, IN=3, CH=3, ATH=11, FORT=12, HP=9, FP=11, speed=5.0, move=10, dodge=8,
        vis=11, SM=0, skill=9, dmg=[1, -2, 'imp'], cow=12, adapted='TA'),
 'Addax cow': a(LST=12, SST=10, CO=9, PR=7, IN=3, CH=3, ATH=11, FORT=12, HP=12, FP=11, speed=5.0, move=10, dodge=8,
        vis=11, SM=1, skill=10, dmg=[1, 0, 'imp'], cow=12, adapted='TA'),
 'Addax bull': a(LST=14, SST=12, CO=9, PR=7, IN=3, CH=3, ATH=12, FORT=13, HP=14, FP=12, speed=5.25, move=10, dodge=8,
        vis=11, SM=1, skill=10, dmg=[1, 1, 'imp'], cow=0, adapted='TA'),
 # dorcas gazelle
 'Dorcas gazelle fawn (newborn)': a(LST=2, SST=3, CO=6, PR=7, IN=3, CH=3, ATH=8, FORT=9, HP=2, FP=4, speed=3.75, move=8, dodge=6,
        vis=12, SM=-3, skill=6, dmg=[1, -5, 'cr'], cow=9, stealth=9),
 'Dorcas gazelle fawn (weeks old)': a(LST=3, SST=4, CO=7, PR=7, IN=3, CH=3, ATH=10, FORT=10, HP=3, FP=8, speed=4.25, move=12, dodge=7,
        vis=12, SM=-3, skill=7, dmg=[1, -5, 'cr'], cow=9),
 'Dorcas gazelle doe': a(LST=5, SST=6, CO=10, PR=8, IN=3, CH=3, ATH=12, FORT=10, HP=6, FP=12, speed=5.5, move=14, dodge=8,
        vis=13, SM=-1, skill=9, dmg=[1, -4, 'imp'], cow=9),
 'Dorcas gazelle buck': a(LST=6, SST=7, CO=10, PR=8, IN=3, CH=3, ATH=12, FORT=11, HP=7, FP=12, speed=5.5, move=14, dodge=8,
        vis=13, SM=-1, skill=10, dmg=[1, -3, 'imp'], cow=12),
 # the rest
 'Arabian bustard (hen)': a(LST=4, SST=5, CO=7, PR=7, IN=2, CH=2, ATH=11, FORT=10, HP=5, FP=11, speed=4.25, move=7, dodge=7,
        vis=14, SM=-2, skill=7, dmg=[1, -4, 'cr'], cow=9, stealth=8),
 'Arabian bustard (male)': a(LST=6, SST=7, CO=7, PR=7, IN=2, CH=2, ATH=11, FORT=10, HP=7, FP=11, speed=4.25, move=7, dodge=7,
        vis=14, SM=-2, skill=8, dmg=[1, -4, 'cr'], cow=9, stealth=8),
 'Cape hare': a(LST=3, SST=3, CO=8, PR=7, IN=2, CH=2, ATH=12, FORT=9, HP=2, FP=12, speed=5.25, move=16, dodge=8,
        vis=12, SM=-3, skill=6, dmg=[1, -5, 'cut'], cow=9, stealth=9),
 'Spurred tortoise (half-grown)': a(LST=7, SST=4, CO=4, PR=5, IN=1, CH=1, ATH=6, FORT=14, HP=8, FP=6, speed=3.0, move=1, dodge=3,
        vis=9, SM=-3, skill=5, dmg=[1, -4, 'cr'], cow=0, DR=3, locDR=SHELL),
 'Spurred tortoise (adult)': a(LST=10, SST=6, CO=4, PR=5, IN=1, CH=1, ATH=7, FORT=15, HP=14, FP=7, speed=3.0, move=1, dodge=3,
        vis=9, SM=-2, skill=5, dmg=[1, -3, 'cr'], cow=0, DR=4, locDR=SHELL2),
 'Diadem snake': a(LST=4, SST=3, CO=9, PR=7, IN=1, CH=1, ATH=9, FORT=11, HP=4, FP=9, speed=5.0, move=3, dodge=7,
        vis=9, SM=-2, skill=9, dmg=[1, -5, 'cut'], cow=9, adapted='TA', stealth=9),
}
ODDS = lambda b: 1 / (1 + (b / 5) ** 2.54)
def implied(p): p = min(max(p, 1e-4), 1 - 1e-4); return 5 * ((1 - p) / p) ** (1 / 2.54)
BUDGETS = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 16]
def nearest(b): return min(BUDGETS, key=lambda x: abs(math.log(x) - math.log(b)))
def run1(name, d, n=1500, tag='r2'):
    d = dict(d)
    if d.get('stealth') is not None: d['stealth'] = d['stealth'] - d['SM']
    L.register({name: d})
    return L.run((name,), n, True if d.get('stealth') is not None else False, tag)
if __name__ == '__main__':
    from multiprocessing import Pool
    names = sys.argv[1:] or list(R)
    with Pool(2) as p:
        res = p.starmap(run1, [(n, R[n]) for n in names])
    out = {}
    for n, r in zip(names, res):
        b = implied(r['win']); out[n] = dict(r, implied=b, budget=nearest(b))
        print(f"{n:34} win {r['win']:.3f} death {r['death']:.3f} implied {b:5.2f} -> {nearest(b)}", flush=True)
    json.dump(out, open(_os.path.join(_HERE, 'r2_') + ('all' if not sys.argv[1:] else 'part') + '.json', 'w'), indent=1)
