import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
"""Level 1 (The Open Bowls) roster: lone Cripple, current play model (flanking, PI fixed, crushing min 1,
no attacker cap, bad footing).  Each entry uses the sand_final5 fields."""
import json, sys, random
sys.path.insert(0, _ROOT)
import play_model as P, roster_final as F, footing, gurps_grap as GG
from gurps_sim3 import T3

def a(**k):
    base = dict(PR=6, AR=0, DR=0, CR=False, HPT=False, flex=False, estimate=False, stealth=None, adapted='')
    base.update(k); base['ST'] = max(base['LST'], base['SST']); base['HT'] = base['FORT']
    return base

L1 = {
 'Cape hare': a(LST=3, SST=3, CO=8, PR=7, IN=2, CH=2, ATH=12, FORT=9, HP=3, FP=12, speed=5.25, move=16, dodge=8,
                vis=12, SM=-3, skill=8, dmg=[1, -5, 'cut'], cow=12, stealth=9),
 'Spotted sandgrouse': a(LST=1, SST=2, CO=7, PR=7, IN=2, CH=3, ATH=12, FORT=9, HP=2, FP=12, speed=4.0, move=6, dodge=7,
                vis=13, SM=-4, skill=7, dmg=[1, -5, 'cr'], cow=9, adapted='TA'),
 'Brown-necked raven': a(LST=2, SST=3, CO=9, PR=10, IN=5, CH=5, ATH=12, FORT=10, HP=3, FP=12, speed=4.75, move=5, dodge=8,
                vis=14, SM=-3, skill=10, dmg=[1, -5, 'cut'], cow=9),
 'Sand boa': a(LST=4, SST=2, CO=7, PR=6, IN=1, CH=1, ATH=8, FORT=12, HP=3, FP=8, speed=4.5, move=2, dodge=6,
                vis=9, SM=-3, skill=10, dmg=[1, -5, 'cut'], cow=9, adapted='TA', stealth=12),
 'Fennec fox': a(LST=2, SST=2, CO=11, PR=9, IN=4, CH=4, ATH=12, FORT=10, HP=2, FP=12, speed=5.25, move=10, dodge=8,
                vis=12, SM=-4, skill=11, dmg=[1, -5, 'cut'], cow=12, adapted='TA'),
 'Sand cat': a(LST=3, SST=4, CO=13, PR=10, IN=4, CH=1, ATH=11, FORT=11, HP=4, FP=11, speed=6.0, move=9, dodge=9,
                vis=13, SM=-3, skill=13, dmg=[1, -3, 'cut'], cow=12, adapted='TA', CR=True, stealth=15),
}

PC_VISION = 6

def register(d=L1):
    for n, o in d.items():
        o = dict(o, name=n)
        if o.get('stealth') is None: o.pop('stealth', None)
        P.R[n] = o; F.R[n] = o
        if o.get('adapted'): footing.ADAPTED.add(n)
        else: footing.ADAPTED.discard(n)
        if o.get('stealth') is not None: F.STILL[n] = o['stealth']; F.SURPRISERS.add(n)
        else:
            # a non-hider he walks into unnoticed ambushes him (GM 2026-12-27): his Vision 6, +10 for
            # plain sight, + its SM, - 2 per level of Cryptic Coloration while it lies still (House_Rulings)
            F.STILL.pop(n, None); F.SURPRISERS.add(n)
            o['notice'] = PC_VISION + 10 + o['SM'] - 2 * o.get('cryptic', 0); P.R[n] = o; F.R[n] = o
register()
P.FOOTING_ON = False   # Level 1 has no bad footing (GM, 2026-11-25)
APPROACH = True   # approach.py: who notices whom on the way in; chargers fight on the slope (GM, 2026-12-27)

def run(names, n=800, blind=None, tag=''):
    """blind=False forces head-on (he looked and saw it); True/None lets surprisers ambush."""
    saved = set(F.SURPRISERS)
    if blind is False: F.SURPRISERS.clear()
    try: return P.play(list(names), 1, n, tag)
    finally: F.SURPRISERS.clear(); F.SURPRISERS.update(saved)

if __name__ == '__main__':
    from multiprocessing import Pool
    jobs = [((n,), False) for n in L1] + [((n,), True) for n in L1 if L1[n].get('stealth')]
    def go(j): return j, run(j[0], 800, j[1])
    with Pool(2) as p:
        for (names, bl), r in p.imap(go, jobs):
            print(('BLIND ' if bl else 'head  ') + ' + '.join(names), r, flush=True)
