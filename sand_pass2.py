"""Second sand pass: cliff fixes, relabelled domestic young, adapted newborn oryx, the ram, the dog."""
import json, copy
from multiprocessing import Pool
import sand_roster as SR, roster_final as F, footing, sand_tune2 as T
R2 = {o['name']: o for o in json.load(open('sand_tune2.json'))}
KEYS = ('ST', 'SST', 'LST', 'HT', 'ATH', 'FORT', 'FP', 'HP', 'dmg')
def rebase(n, **upd):
    o = R2[n]; b = {k: o[k] for k in KEYS}; b['estimate'] = o['estimate']; b.update(upd); SR.D[n] = b
    for k in ('CO', 'speed', 'dodge', 'skill'):
        if k in o: F.R[n][k] = o[k]
def rename(old, new, **upd):
    r = copy.deepcopy(F.R[old]); r['name'] = new; F.R[new] = r
    o = R2[old]; b = {k: o[k] for k in KEYS}; b['estimate'] = o['estimate']; b.update(upd); SR.D[new] = b
    for k in ('CO', 'speed', 'dodge', 'skill'):
        if k in o: F.R[new][k] = o[k]
    SR.SANDTIER[new] = SR.SANDTIER.pop(old)
for n in ('Striped hyena', 'Honey badger', 'Feral donkey (yearling)', 'Cheetah', 'Oryx calf', 'Feral donkey foal'): rebase(n)
rebase('Oryx calf (newborn)'); SR.D['Oryx calf (newborn)'].update({k: v for k, v in zip(KEYS, (3, 3, 3, 9, 8, 9, 4, 3, [1, -5, 'cr']))})
footing.SAND_TA.add('Oryx calf (newborn)'); footing.ADAPTED.add('Oryx calf (newborn)')
rename('Goat kid (newborn, strayed)', 'Goat kid (weaned, strayed)', ATH=11, FORT=12, HT=12, FP=8)
rename('Lamb (newborn, strayed)', 'Lamb (weaned, strayed)', ATH=10, FORT=11, HT=11, FP=8)
rename('Donkey foal (newborn)', 'Donkey foal (weeks old)', ATH=10, FORT=11, HT=11, FP=8)
rebase('Feral dog')
# the ram replaces Rüppell's fox in Elite
SR.SANDTIER.pop("Rüppell's fox"); footing.SAND_TA.discard("Rüppell's fox"); footing.ADAPTED.discard("Rüppell's fox")
SR.SANDTIER["Ram (herder's, fat-tailed)"] = 'Elite'
r, b = SR.rec("Ram (herder's, fat-tailed)", 10, 10, 10, 8, 6, 3, 0, 3, 11, 12, 11, 10, 7, 11, 0, 1, [1, -1, 'cr'], 1, False, False, 9)
F.R[r['name']] = r; SR.D[r['name']] = b
def tune(a):
    n, krange, cos = a
    return T.tune((n, krange, cos))
JOBS = [('Striped hyena', range(-1, 1), (0,)), ('Honey badger', range(-1, 1), (0,)), ('Feral donkey (yearling)', range(-1, 1), (0,)),
        ('Cheetah', range(-1, 1), (0,)), ('Oryx calf', range(-1, 2), (0,)), ('Feral donkey foal', range(-1, 2), (0,)),
        ('Oryx calf (newborn)', range(-1, 3), (0,)), ('Goat kid (weaned, strayed)', range(-3, 2), (0,)),
        ('Lamb (weaned, strayed)', range(-3, 2), (0,)), ('Donkey foal (weeks old)', range(-3, 2), (0,)),
        ('Feral dog', range(-1, 3), (-1, 0, 1)), ("Ram (herder's, fat-tailed)", range(-3, 3), (-1, 0, 1))]
if __name__ == '__main__':
    with Pool(2) as p:
        res = []
        for o in p.imap_unordered(tune, JOBS):
            res.append(o); print(json.dumps(o, ensure_ascii=False), flush=True)
    json.dump(res, open('sand_pass2.json', 'w'), indent=1, ensure_ascii=False)
