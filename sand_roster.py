"""Sand calibration (2026-11-15): tier on loose sand for every creature, the five new creatures,
and base stats to tune from (firm-ground final sizes for existing animals)."""
import json
import roster_final as F, footing
D = json.load(open('final_roster_firm.json'))
SANDTIER = {
 'Oryx calf (newborn)': 'Weak', 'Gazelle fawn (newborn)': 'Weak', 'Goat kid (newborn, strayed)': 'Weak',
 'Camel calf (newborn)': 'Weak', 'Donkey foal (newborn)': 'Weak', 'Lamb (newborn, strayed)': 'Weak',
 'Dabb lizard': 'Standard', 'Egyptian dabb': 'Standard', 'Camel calf': 'Standard', 'Feral donkey foal': 'Standard',
 'Oryx calf': 'Standard', 'Houbara bustard': 'Standard',
 'Feral donkey (yearling)': 'Elite', 'Sand gazelle (doe)': 'Elite', 'Nubian ibex (yearling)': 'Elite',
 'Feral dog': 'Elite', 'Lappet-faced vulture': 'Elite', "Rüppell's fox": 'Elite',
 'Desert monitor (young)': 'Apex', 'Ostrich chick': 'Apex', 'Sand gazelle (buck)': 'Apex',
 'Striped hyena (yearling)': 'Apex', 'Honey badger (young)': 'Apex', 'Oryx (yearling)': 'Apex',
 'Jackal (young)': 'Boss', 'Desert wolf (young)': 'Boss', 'Ostrich (yearling)': 'Boss', 'Striped hyena': 'Boss',
 'Honey badger': 'Boss', 'Cheetah': 'Boss',
 'Ostrich (big male)': 'Beyond', 'Camel bull (in rut)': 'Beyond', 'Oryx bull': 'Beyond', 'Caracal': 'Beyond',
 'Jackal (big male)': 'Beyond', 'Crested porcupine': 'Beyond', 'Desert leopard (young)': 'Beyond',
 'Desert leopard': 'Beyond', 'Erg lioness': 'Beyond'}
def rec(name, ST, L, S, CO, PR, IN, AR, CH, A, Fo, FP, HP, move, vis, SM, sk, dmg, DR=0, CR=False, HPT=False, cow=9):
    speed = (CO + PR) / 4
    return dict(name=name, tier=SANDTIER[name], ST=S, CO=CO, PR=PR, IN=IN, AR=AR, CH=CH, HT=Fo, HP=HP, speed=speed,
                move=move, dodge=int(speed) + 3 + (1 if CR else 0), vis=vis, SM=SM, skill=CO + sk, dmg=dmg, DR=DR, CR=CR,
                HPT=HPT, cow=cow, flex=False), dict(ST=S, SST=S, LST=L, HT=Fo, ATH=A, FORT=Fo, FP=FP, HP=HP, dmg=dmg, estimate=True)
NEW = {}
for args in [
    ('Lamb (newborn, strayed)', 4, 4, 3, 5, 6, 3, 0, 3, 8, 10, 4, 4, 6, 11, -1, 0, [1, -5, 'cr'], 0, False, False, 9),
    ('Nubian ibex (yearling)', 9, 9, 9, 11, 7, 3, 0, 3, 12, 12, 12, 9, 10, 12, 0, 0, [1, -2, 'cr'], 0, False, False, 9),
    ('Feral dog', 7, 6, 7, 12, 8, 4, 2, 4, 13, 11, 13, 7, 14, 12, -1, 1, [1, -3, 'cut'], 0, False, False, 9),
    ('Lappet-faced vulture', 8, 6, 8, 9, 8, 3, 0, 3, 12, 11, 12, 8, 4, 15, 0, 1, [1, -2, 'cut'], 0, False, False, 9),
    ("Rüppell's fox", 3, 3, 3, 11, 9, 4, 2, 2, 12, 10, 12, 4, 10, 12, -2, 1, [1, -5, 'cut'], 0, False, False, 12)]:
    r, b = rec(*args); NEW[r['name']] = (r, b)
footing.SAND_TA.add("Rüppell's fox"); footing.ADAPTED.add("Rüppell's fox")
for n, (r, b) in NEW.items():
    F.R[n] = r; D[n] = b
for n, t in SANDTIER.items(): F.R[n]['tier'] = t
F.MATCH['Beyond'] = (16, 1)
BASE = D
