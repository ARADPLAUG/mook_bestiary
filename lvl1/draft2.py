import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import level1 as L
from level1 import a
SHELL = {'skull': 1, 'face': 1, 'neck': 1, 'arm': 1, 'leg': 1, 'hand': 1, 'foot': 1, 'groin': 3}
D = {
 'Addax calf (newborn)': a(LST=4, SST=4, CO=5, PR=6, IN=3, CH=3, ATH=8, FORT=9, HP=3, FP=4, speed=3.25, move=6, dodge=6,
                vis=11, SM=-1, skill=5, dmg=[1, -5, 'cr'], cow=9, adapted='TA'),
 'Dorcas fawn': a(LST=3, SST=4, CO=7, PR=7, IN=3, CH=3, ATH=10, FORT=10, HP=3, FP=8, speed=4.25, move=12, dodge=7,
                vis=12, SM=-2, skill=7, dmg=[1, -5, 'cr'], cow=9, stealth=9),
 'Arabian bustard': a(LST=5, SST=6, CO=7, PR=7, IN=2, CH=2, ATH=11, FORT=10, HP=6, FP=11, speed=4.25, move=7, dodge=7,
                vis=14, SM=-2, skill=7, dmg=[1, -4, 'cr'], cow=9, stealth=8),
 'Spurred tortoise (young)': a(LST=6, SST=4, CO=4, PR=5, IN=1, CH=1, ATH=6, FORT=14, HP=6, FP=6, speed=3.0, move=1, dodge=3,
                vis=9, SM=-2, skill=5, dmg=[1, -4, 'cr'], cow=0, DR=3, locDR=SHELL),
 'Diadem snake': a(LST=4, SST=3, CO=9, PR=7, IN=1, CH=1, ATH=9, FORT=11, HP=4, FP=9, speed=5.0, move=3, dodge=7,
                vis=9, SM=-2, skill=9, dmg=[1, -5, 'cut'], cow=9),
 'Cape hare': a(LST=3, SST=3, CO=8, PR=7, IN=2, CH=2, ATH=12, FORT=9, HP=3, FP=12, speed=5.25, move=16, dodge=8,
                vis=12, SM=-3, skill=6, dmg=[1, -5, 'cut'], cow=9, stealth=9),
}
L.register(D)
if __name__ == '__main__':
    from multiprocessing import Pool
    jobs = [((n,), False) for n in D] + [((n,), True) for n in D if D[n].get('stealth')]
    with Pool(2) as p:
        for (names, bl), r in zip(jobs, p.starmap(L.run, [(j[0], 600, j[1]) for j in jobs])):
            print(('BLIND ' if bl else 'head  ') + ' + '.join(names), r, flush=True)
