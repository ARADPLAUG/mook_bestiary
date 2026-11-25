"""Assemble the final sand roster (all passes) into sand_final.json."""
import json, copy
import sand_pass3, sand_pass2 as P2, sand_roster as SR, roster_final as F, footing
from split_roster import SPLIT
P = {}
for f in ('sand_tune2.json', 'sand_pass2.json', 'sand_pass3.json', 'sand_pass4.json'):
    for o in json.load(open(f)): P[(o['name'], o['tier'])] = o
TIERS = {
 'Weak': ['Gazelle fawn (newborn)', 'Oryx calf (weeks old)', 'Goat kid (weaned, strayed)', 'Lamb (weaned, strayed)', 'Camel calf (newborn)', 'Donkey foal (weeks old)'],
 'Standard': ['Dabb lizard', 'Egyptian dabb', 'Camel calf', 'Feral donkey foal', 'Oryx calf', 'Houbara bustard'],
 'Elite': ['Feral donkey (yearling)', 'Sand gazelle (doe)', 'Nubian ibex (yearling)', 'Feral dog', 'Lappet-faced vulture', "Ram (herder's, fat-tailed)"],
 'Apex': ['Desert monitor (young)', 'Ostrich chick', 'Sand gazelle (buck)', 'Striped hyena (yearling)', 'Honey badger (young)', 'Honey badger'],
 'Boss': ['Jackal (young)', 'Desert wolf (young)', 'Ostrich (yearling)', 'Striped hyena', 'Cheetah', 'Oryx (yearling)'],
 'Beyond': ['Ostrich (big male)', 'Camel bull (in rut)', 'Oryx bull', 'Caracal', 'Jackal (big male)', 'Crested porcupine',
            'Desert leopard (young)', 'Desert leopard', 'Erg lioness']}
FIELDS = ('CO', 'PR', 'IN', 'AR', 'CH', 'speed', 'move', 'dodge', 'vis', 'SM', 'skill', 'DR', 'CR', 'HPT', 'cow', 'flex')
OUT = {}
firm = json.load(open('final_roster_firm.json'))
for tier, names in TIERS.items():
    for n in names:
        r = F.R[n]
        if tier == 'Beyond':
            if n in firm: o = {k: firm[n][k] for k in ('ST', 'SST', 'LST', 'HT', 'ATH', 'FORT', 'FP', 'HP', 'dmg')}
            else:
                L, S, A, Fo, _ = SPLIT[n]; o = dict(ST=S, SST=S, LST=L, HT=Fo, ATH=A, FORT=Fo, FP=A, HP=r['HP'], dmg=r['dmg'])
        else:
            o = dict(P[(n, tier)])
        rec = {k: r[k] for k in FIELDS}
        for k in ('CO', 'speed', 'dodge', 'skill'):
            if k in o: rec[k] = o[k]
        rec.update({k: v for k, v in o.items() if k not in rec})
        rec.update(name=n, tier=tier, adapted=('TA' if n in footing.SAND_TA else 'SF' if n in footing.SAND_SF else ''),
                   surpriser=n in F.SURPRISERS, stealth=F.STILL.get(n))
        OUT[n] = rec
json.dump(OUT, open('sand_final.json', 'w'), indent=1, ensure_ascii=False)
# report + uniqueness
keys = {}
for n, o in OUT.items():
    k = tuple(str(o.get(f)) for f in ('LST', 'SST', 'CO', 'PR', 'IN', 'AR', 'CH', 'ATH', 'FORT', 'HP', 'FP', 'speed', 'move', 'dodge', 'vis', 'SM', 'skill', 'dmg', 'DR', 'CR', 'cow'))
    if k in keys: print('IDENTICAL', n, keys[k])
    keys[k] = n
for t in TIERS:
    if t == 'Beyond': continue
    ps = [OUT[n]['p'] for n in TIERS[t]]
    print(t, len(TIERS[t]), 'sand', min(ps), '-', max(ps))
for n, o in OUT.items():
    if o['tier'] != 'Beyond' and not (0.40 <= o['p'] <= 0.60): print('OUTSIDE', n, o['p'])
print('total', len(OUT))
