"""The Erg Trail roster as published (bestiary rev 98), parsed from its stat blocks."""
import json, re
import gurps_grap as GG
from gurps_sim3 import T3
import badger_flex   # Flexibility (+3 break free) via t.break_bonus

NAMES = ['Oryx calf (newborn)', 'Gazelle fawn (newborn)', 'Goat kid (newborn, strayed)', 'Houbara bustard',
         'Camel calf (newborn)', 'Donkey foal (newborn)',
         'Dabb lizard', 'Egyptian dabb', 'Camel calf', 'Feral donkey foal', 'Oryx calf', 'Sand gazelle (doe)',
         'Ostrich chick', 'Sand gazelle (buck)', 'Striped hyena (yearling)', 'Honey badger (young)',
         'Oryx (yearling)', 'Feral donkey (yearling)',
         'Ostrich (yearling)', 'Striped hyena', 'Honey badger', 'Desert monitor (young)', 'Jackal (young)',
         'Desert wolf (young)',
         'Ostrich (big male)', 'Camel bull (in rut)', 'Oryx bull', 'Cheetah', 'Caracal', 'Jackal (big male)',
         'Crested porcupine', 'Desert leopard (young)', 'Desert leopard', 'Erg lioness']
TIER = (['Weak'] * 6 + ['Standard'] * 6 + ['Elite'] * 6 + ['Apex'] * 6 + ['Boss'] * 6 + ['Beyond'] * 4)
MATCH = {'Weak': (1, 2), 'Standard': (1, 1), 'Elite': (2, 1), 'Apex': (4, 1), 'Boss': (8, 1), 'Beyond': (8, 1)}
# Stealth roll used for surprise: hiders lying still (skill + Chameleon +2), hunters lying in wait
STILL = {'Gazelle fawn (newborn)': 9, 'Houbara bustard': 7, 'Dabb lizard': 9, 'Egyptian dabb': 9, 'Ostrich chick': 6,
         'Desert monitor (young)': 10, 'Jackal (young)': 12, 'Desert wolf (young)': 12, 'Caracal': 18,
         'Jackal (big male)': 14, 'Cheetah': 15, 'Desert leopard (young)': 17, 'Desert leopard': 20, 'Erg lioness': 17}
SURPRISERS = set(STILL)

def num(s): return int(s.replace('−', '-').replace('+', ''))

def parse(lines):
    a = dict(re.findall(r'(ST|CO|PR|IN|AR|CH|HT) (\d+)', lines[0]))
    b = re.search(r'HP (\d+) · Speed ([\d.]+) · Move (\d+) · Dodge (\d+) · Vision (\d+) · SM ([−+]?\d+)', lines[1])
    c = re.search(r': (\d+): (\d+)d([−+]\d+)? (cr|cut|imp) · DR (\d+)', ': ' + lines[2].split(' ', 1)[1] if False else lines[2])
    c = re.search(r' (\d+): (\d+)d([−+]\d+)? (cr|cut|imp) · DR (\d+)', lines[2])
    tr = lines[3]
    cow = re.search(r'Cowardice \((\d+)\)', tr)
    return dict(**{k: int(v) for k, v in a.items()}, HP=int(b[1]), speed=float(b[2]), move=int(b[3]),
                dodge=int(b[4]), vis=int(b[5]), SM=num(b[6]), skill=int(c[1]), dmg=[int(c[2]), num(c[3]) if c[3] else 0, c[4]],
                DR=int(c[5]), CR='Combat Reflexes' in tr, HPT='High Pain Threshold' in tr,
                cow=int(cow[1]) if cow else 0, flex='Flexibility' in tr)

blocks = json.load(open('doc_statlines.json'))
R = {}
for name, tier, (_, lines) in zip(NAMES, TIER, blocks):
    R[name] = dict(name=name, tier=tier, **parse(lines))
R['Crested porcupine']['spines'] = (1, 0)

def mk(name, **over):
    r = {**R[name], **over}; d = r['dmg']
    t = T3(name, r['ST'], r['CO'], r['IN'], r['HT'], r['HP'], 10, r['vis'], r.get('FP', r['HT']), r['speed'], r['move'],
           r['skill'], d[0], d[1], d[2], parry=0, dodge=r['dodge'], DR=r['DR'], CR=r['CR'], HPT=r['HPT'],
           stealth=r.get('stealth', STILL.get(name, -99)), CO=r['CO'], PR=r['PR'], IN=r['IN'], AR=r['AR'],
           CH=r['CH'], SM=r['SM'], natural=True, swinging=False)
    t.cowardice = r['cow']; t.spines = r.get('spines')
    if r['flex']: t.break_bonus = 3
    if r.get('locDR'): t.locDR = dict(r['locDR'])
    t.LST = r.get('LST', r['ST']); t.SST = r.get('SST', r['ST'])
    t.ATH = r.get('ATH', r['HT']); t.FORT = r.get('FORT', r['HT'])
    return t

# ---- 2026-11-06: young animals are not as hale as adults; FP set independently of HT
NEWBORN = ['Oryx calf (newborn)', 'Gazelle fawn (newborn)', 'Goat kid (newborn, strayed)',
           'Camel calf (newborn)', 'Donkey foal (newborn)']
MONTHS = ['Camel calf', 'Oryx calf', 'Feral donkey foal', 'Ostrich chick']
for n in NEWBORN: R[n].update(HT=9, FP=4)
for n in MONTHS: R[n].update(HT=11, FP=8)

# ---- 2026-11-07: oryx hide is thick on the neck and forequarters only (DR 1 there, 0 elsewhere)
ORYX_HIDE = {'skull': 0, 'face': 0, 'groin': 0, 'arm': 0, 'leg': 0, 'hand': 0, 'foot': 0}
for n in ('Oryx (yearling)', 'Oryx bull'): R[n]['locDR'] = ORYX_HIDE

# ---- 2026-11-24: thick hide on the neck and body only for the striped hyenas, the young desert
# wolf, the leopards and the lioness (DR 1 there; 0 on skull, face, groin, limbs, hands, feet)
for n in ('Striped hyena (yearling)', 'Striped hyena', 'Desert wolf (young)', 'Desert leopard (young)',
          'Desert leopard', 'Erg lioness'):
    if n in R: R[n]['locDR'] = ORYX_HIDE
# ---- 2026-11-25: flanking (see flanking.py) is part of the model from now on
