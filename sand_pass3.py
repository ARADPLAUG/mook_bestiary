import json, copy
from multiprocessing import Pool
import sand_pass2 as P2, sand_roster as SR, roster_final as F, footing, sand_tune2 as T
# newborn oryx: unadapted again, relabelled weeks old (young toughness), from its firm-ground size
footing.SAND_TA.discard('Oryx calf (newborn)'); footing.ADAPTED.discard('Oryx calf (newborn)')
r = copy.deepcopy(F.R['Oryx calf (newborn)']); r['name'] = 'Oryx calf (weeks old)'; F.R[r['name']] = r
base = dict(json.load(open('final_roster_firm.json'))['Oryx calf (newborn)']); base.update(ATH=10, FORT=11, HT=11, FP=8)
SR.D['Oryx calf (weeks old)'] = base; SR.SANDTIER['Oryx calf (weeks old)'] = SR.SANDTIER.pop('Oryx calf (newborn)')
F.R['Oryx calf (weeks old)']['tier'] = 'Weak'
# swap test: honey badger back to Apex (from firm size), young monitor up to Boss (from its sand fit)
F.R['Honey badger']['tier'] = 'Apex'; SR.D['Honey badger'] = json.load(open('final_roster_firm.json'))['Honey badger']
P2.rebase('Desert monitor (young)') if 'Desert monitor (young)' in P2.R2 else None
F.R['Desert monitor (young)']['tier'] = 'Boss'
JOBS = [('Oryx calf (weeks old)', range(0, 5), (0,)), ("Ram (herder's, fat-tailed)", range(-4, 2), (-2, -1)),
        ('Honey badger', range(-3, 1), (0,)), ('Desert monitor (young)', range(0, 5), (0,))]
if __name__ == '__main__':
    with Pool(2) as p:
        res = []
        for o in p.imap_unordered(P2.tune, JOBS):
            res.append(o); print(json.dumps(o, ensure_ascii=False), flush=True)
    json.dump(res, open('sand_pass3.json', 'w'), indent=1, ensure_ascii=False)
