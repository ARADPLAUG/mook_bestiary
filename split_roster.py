"""Per-species split of ST into Lifting/Striking and HT into Athleticism/Fortitude (2026-11-09).
Values are (Lifting ST, Striking ST, Athleticism, Fortitude) at the current size; adults' FP = Athleticism,
the young keep their fixed FP (newborns 4, months-old 8)."""
import json
import roster_final as F
WHY = {}
SPLIT = {
 # Weak
 'Oryx calf (newborn)':        (3, 3, 8, 9,  "wobbly and quick to tire; nothing else stands out"),
 'Gazelle fawn (newborn)':     (2, 3, 8, 9,  "a few kilos with no purchase on the ground, so easily held"),
 'Goat kid (newborn, strayed)':(4, 4, 9, 10, "goats are hardy"),
 'Houbara bustard':            (2, 3, 12, 9, "a strong flier on hollow bones: athletic, fragile, light to hold"),
 'Camel calf (newborn)':       (6, 4, 8, 10, "heavy and hard to shift, but its kicks are clumsy"),
 'Donkey foal (newborn)':      (4, 5, 9, 10, "already kicks well; donkeys are tough"),
 # Standard
 'Dabb lizard':                (7, 5, 10, 13, "wedges itself in and holds on; low reptile stamina, very tough"),
 'Egyptian dabb':              (9, 7, 10, 14, "as the dabb, heavier"),
 'Camel calf':                 (8, 6, 11, 11, "leans its weight on whoever holds it; kicks less than it weighs"),
 'Feral donkey foal':          (9, 9, 11, 12, "donkeys are tough"),
 'Oryx calf':                  (8, 9, 12, 11, "light, butts hard, a desert runner"),
 'Sand gazelle (doe)':         (7, 8, 12, 10, "light and fast, a sprinter, fragile"),
 # Elite
 'Ostrich chick':              (3, 5, 12, 10, "all legs: kicks above its weight, nothing to hold on with"),
 'Sand gazelle (buck)':        (7, 8, 12, 10, "as the doe, with horns"),
 'Striped hyena (yearling)':   (6, 7, 13, 13, "bone-cracking bite"),
 'Honey badger (young)':       (5, 4, 12, 14, "digger's strength and famously hard to hurt"),
 'Oryx (yearling)':            (9, 10, 13, 12, "drives its horns hard; desert stamina"),
 'Feral donkey (yearling)':    (10, 10, 12, 13, "donkeys are tough"),
 # Apex
 'Ostrich (yearling)':         (12, 15, 13, 11, "a kick far stronger than its grip or bracing; light bones"),
 'Striped hyena':              (10, 11, 13, 13, "bone-cracking bite"),
 'Honey badger':               (8, 7, 12, 14, "digger's strength and famously hard to hurt"),
 'Desert monitor (young)':     (7, 7, 10, 13, "low reptile stamina, very tough"),
 'Jackal (young)':             (4, 4, 13, 11, "an endurance trotter, lightly built"),
 'Desert wolf (young)':        (4, 5, 14, 12, "a long-distance pack hunter with a stronger bite"),
 # Boss
 'Ostrich (big male)':         (18, 22, 13, 11, "a kick that can open a belly; light frame for its size"),
 'Camel bull (in rut)':        (32, 27, 13, 14, "half a tonne to shift, hard to hurt"),
 'Oryx bull':                  (16, 17, 13, 12, "drives its horns hard; desert stamina"),
 'Cheetah':                    (8, 9, 12, 9,  "a sprinter: light, fragile, built to run"),
 'Caracal':                    (9, 9, 13, 12, "explosive leaper"),
 'Jackal (big male)':          (9, 9, 13, 12, "an endurance trotter"),
 # Beyond (not re-sized; ladders rerun)
 'Crested porcupine':          (7, 7, 11, 14, "slow and armoured in quills, very hard to kill"),
 'Desert leopard (young)':     (12, 11, 12, 13, "hauls kills into trees"),
 'Desert leopard':             (15, 14, 12, 13, "hauls kills into trees"),
 'Erg lioness':                (19, 20, 12, 14, "a killing bite; hard to stop"),
}
YOUNG_FP = {n: (4 if '(newborn' in n else 8) for n in F.NEWBORN + F.MONTHS}
if __name__ == '__main__':
    D = json.load(open('final_roster.json'))
    for n in F.NAMES:
        L, S, A, Fo, why = SPLIT[n]
        st = D[n]['ST'] if n in D else F.R[n]['ST']
        ht = D[n]['HT'] if n in D else F.R[n]['HT']
        fp = YOUNG_FP.get(n, A)
        print(f"{n:28} ST {st:2}→L{L:2}/S{S:2}  HT {ht:2}→A{A:2}/F{Fo:2}  FP {fp:2} | {why}")
