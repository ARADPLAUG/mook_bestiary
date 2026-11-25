"""
Erg Trail bestiary: species-plausible stat blocks, each sized within its species'
realistic range so that it hits its tier against Puddle.

Tier definition (the GM's): each tier is twice the last, Standard = Puddle.
  Weak:     1 Puddle vs 2 of them   -> 50%
  Standard: 1 Puddle vs 1           -> 50%
  Elite:    2 Puddles vs 1          -> 50%
  Apex:     4 Puddles vs 1          -> 50%
  Boss:     8 Puddles vs 1          -> 50%
Calibrated against Puddle at full health (HP 11, FP 12) with a crude fire-hardened
wooden spear, two-handed (Spear-11, 1d imp).  Open ground, no surprise.
"""
import math, random, json, sys, statistics
from dataclasses import replace
import gurps_sim3 as S
from gurps_sim3 import T3
from gurps_sim2 import thrust

# ------------------------------------------------------------------ Puddle
def puddle(armed=True):
    """Puddle from his sheet: ST 10, CO 10, PR 11, IN 7, AR 12, CH 6, HT 12; HP 11,
    FP 12, Will 12, Vision 12, Speed 5.25, Move 5, Dodge 8.  Spear-11 (CO/A)."""
    if armed:   # fire-hardened stick spear, two hands: thr+2 imp -> 1d imp; Parry 3+11/2 = 8
        return T3('Puddle', 10, 10, 7, 12, 11, 12, 12, 12, 5.25, 5, 11, 1, 0, 'imp',
                  parry=8, dodge=8, DR=0, stealth=5, CO=10, PR=11, IN=7, AR=12, CH=6,
                  swinging=False)
    # bare-handed: punch thr-1 cr = 1d-3, at CO 10 (no Brawling); parry 3+10/2 = 8
    return T3('Puddle', 10, 10, 7, 12, 11, 12, 12, 12, 5.25, 5, 10, 1, -3, 'cr',
              parry=8, dodge=8, DR=0, stealth=5, CO=10, PR=11, IN=7, AR=12, CH=6,
              natural=True)

# ------------------------------------------------------------------ species
# name, tier, ST range (plausible), base ST, HP offset, CO, PR, IN, AR, CH, HT,
# skill offset (natural attack skill = CO + offset), damage (vs thrust), dtype,
# DR, SM, Move, Combat Reflexes, High Pain Threshold, Cowardice (0 = none), Vision, notes
SPECIES = [
 # ---------------- Weak: Puddle beats two of them half the time
 dict(name='Desert monitor', tier='Weak', st=(7, 13), ST=10, hp=1, CO=9, PR=7, IN=2, AR=0, CH=2, HT=12,
      sk=1, dmg=0, dt='cut', DR=1, SM=-1, move=5, CR=False, HPT=False, cow=12, vis=11,
      note='Big sand-coloured lizard, 1.2 m. Bites and holds; turns on whatever hurt it last.'),
 dict(name='Ostrich', tier='Weak', st=(10, 18), ST=12, hp=0, CO=11, PR=7, IN=2, AR=0, CH=3, HT=12,
      sk=1, dmg=2, dt='cut', DR=0, SM=1, move=16, CR=False, HPT=False, cow=9, vis=14,
      note='Forward kick with a hooked toe-claw that can open a belly. Panics and runs once struck.'),
 dict(name='Caracal (young)', tier='Weak', st=(4, 8), ST=6, hp=0, CO=14, PR=10, IN=3, AR=0, CH=2, HT=12,
      sk=2, dmg=0, dt='cut', DR=0, SM=-1, move=11, CR=True, HPT=False, cow=15, vis=14,
      note='Half-grown desert lynx. Explosive and very hard to hit, but light.'),
 # ---------------- Standard: one beats Puddle half the time
 dict(name='Jackal', tier='Standard', st=(5, 11), ST=8, hp=0, CO=13, PR=9, IN=4, AR=2, CH=4, HT=12,
      sk=1, dmg=0, dt='cut', DR=0, SM=-1, move=11, CR=True, HPT=False, cow=12, vis=13,
      note='Golden jackal of the ridgelines. Hunts in pairs and loose packs, goes for legs and throat.'),
 dict(name='Honey badger', tier='Standard', st=(5, 10), ST=7, hp=2, CO=11, PR=9, IN=4, AR=2, CH=1, HT=13,
      sk=2, dmg=0, dt='cut', DR=2, SM=-2, move=6, CR=True, HPT=True, cow=0, vis=11,
      note='Ratel. Thick loose hide, ignores pain, never backs down.'),
 dict(name='Striped hyena', tier='Standard', st=(7, 13), ST=10, hp=1, CO=11, PR=9, IN=4, AR=2, CH=4, HT=13,
      sk=2, dmg=1, dt='cut', DR=1, SM=-1, move=9, CR=True, HPT=False, cow=12, vis=13,
      note='Bone-cracking jaws. Usually a scavenger; dangerous when it commits.'),
 dict(name='Desert wolf', tier='Standard', st=(5, 10), ST=8, hp=1, CO=13, PR=10, IN=4, AR=2, CH=5, HT=13,
      sk=1, dmg=0, dt='cut', DR=1, SM=-1, move=11, CR=True, HPT=False, cow=15, vis=13,
      note='Small pale desert wolf, a yearling or lean female.'),
 # ---------------- Elite: beats two Puddles half the time
 dict(name='Desert leopard', tier='Elite', st=(10, 16), ST=13, hp=0, CO=14, PR=11, IN=4, AR=0, CH=2, HT=13,
      sk=2, dmg=1, dt='cut', DR=1, SM=0, move=11, CR=True, HPT=False, cow=15, vis=14,
      note='Ambush hunter that works the ridges at dusk. Goes for the throat.'),
 dict(name='Erg lion', tier='Elite', st=(16, 26), ST=21, hp=0, CO=13, PR=10, IN=4, AR=0, CH=4, HT=13,
      sk=2, dmg=2, dt='cut', DR=1, SM=1, move=11, CR=True, HPT=False, cow=0, vis=13,
      note='Pale-maned desert lion. Claws and bite.'),
]
MATCH = {'Weak': (1, 2), 'Standard': (1, 1), 'Elite': (2, 1), 'Apex': (4, 1), 'Boss': (8, 1)}

def build(sp, ST=None, hp_extra=0):
    ST = sp['ST'] if ST is None else ST
    n, add = thrust(ST)
    add += sp['dmg']
    while add >= 4: n += 1; add -= 4                    # GURPS-style dice conversion approx.
    speed = (sp['CO'] + sp['PR']) / 4
    dodge = int(speed) + 3 + (1 if sp['CR'] else 0)
    t = T3(sp['name'], ST, sp['CO'], sp['IN'], sp['HT'], max(3, ST + sp['hp'] + hp_extra), 10,
           sp['vis'], sp['HT'], speed, sp['move'], sp['CO'] + sp['sk'], n, add, sp['dt'],
           parry=0, dodge=dodge, DR=sp['DR'], CR=sp['CR'], HPT=sp['HPT'], stealth=sp['CO'] + 1,
           CO=sp['CO'], PR=sp['PR'], IN=sp['IN'], AR=sp['AR'], CH=sp['CH'],
           aggressive=sp.get('aggressive', False), SM=sp['SM'], natural=True,
           swinging=False)
    t.cowardice = sp['cow']
    return t

def p_win(sp, ST, hp_extra=0, n=400, armed=True, seed=None):
    if seed is not None: random.seed(seed)
    k_p, k_e = MATCH[sp['tier']]
    r = S.run([puddle(armed)] * k_p, [build(sp, ST, hp_extra)] * k_e, n=n)
    return r['win_a'], r

def tune(sp):
    """Find the ST in the species' range nearest 50%, then trim with HP."""
    lo, hi = sp['st']
    random.seed(hash(sp['name']) % 10**6)
    w_lo = p_win(sp, lo)[0]; w_hi = p_win(sp, hi)[0]
    if w_lo < 0.5:
        return dict(ok=False, why=f"too strong even at ST {lo} (P={w_lo:.2f})", ST=lo, hp=0)
    if w_hi > 0.5:
        return dict(ok=False, why=f"too weak even at ST {hi} (P={w_hi:.2f})", ST=hi, hp=0)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if p_win(sp, mid)[0] > 0.5: lo = mid
        else: hi = mid
    best = None
    for ST in (lo, hi):
        for hpx in range(-3, 4):
            w = p_win(sp, ST, hpx, n=300)[0]
            if best is None or abs(w - 0.5) < abs(best[2] - 0.5):
                best = (ST, hpx, w)
    ST, hpx, _ = best
    w, r = p_win(sp, ST, hpx, n=3000, seed=7)
    wu = p_win(sp, ST, hpx, n=1500, armed=False, seed=8)[0]
    t = build(sp, ST, hpx)
    solo = S.run([puddle()], [t], n=1500)['win_a'] if MATCH[sp['tier']] != (1, 1) else w
    return dict(ok=abs(w - 0.5) <= 0.06, ST=ST, hp=t.HP, p=w, p_unarmed=wu, p_solo=solo,
                rounds=r['rounds'], death=r['a_death_any'], fled=r['fled_b'])

if __name__ == '__main__':
    from multiprocessing import Pool
    with Pool(2) as pool:
        res = pool.map(tune, SPECIES)
    out = []
    for sp, r in zip(SPECIES, res):
        out.append(dict(name=sp['name'], tier=sp['tier'], **r))
        print(sp['tier'], sp['name'], r, flush=True)
    json.dump(out, open('erg_trail_tuning.json', 'w'), indent=1)
