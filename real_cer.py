import math, random, itertools, statistics
from gurps_sim import *

WM = {'Swashbuckler'}
def cer(t):
    # ---- OR ----
    if t.attacks > 1:  # Rapid Strike (WM halves penalty)
        atk = (t.skill - t.atk_pen - 10) * t.attacks
    else:
        atk = t.skill - 10
    if t.name in WM: atk += 3
    base = math.ceil(t.dice * 3.5 + t.add)
    mult = {'cut': 1.5, 'imp': 2.0, 'cr': 1.0, 'pi': 1.0}[t.dtype]
    dmg = math.ceil(base * mult)
    OR = atk + dmg + (t.FP - 10) + (t.move - 6)
    # ---- PR ----
    ad = max(2 * (t.dodge - 8), t.parry - 8 + (1 if t.name in WM else 0), t.block - 8)
    dr = math.ceil(t.DR)  # average of 4 locations, uniform DR assumed
    hlth = (t.HT - 10) + (2 if t.HPT else 0)
    hp = t.HP - 10
    will = (t.Will - 10) + (1 if t.CR else 0)
    PR = ad + dr + hlth + hp + will
    return OR, PR, max(1, OR + PR)

if __name__ == '__main__':
    random.seed(7)
    for b in BUILDS:
        o, p, c = cer(b)
        print(f"{b.name:13s} OR {o:3d} PR {p:3d} CER {c:3d}   (my old proxy {proxy_rating(b):.1f})")
    print()
    rows = []
    for a, b in itertools.combinations(BUILDS, 2):
        r = run([a], [b], n=2000)
        rows.append((a.name, b.name, cer(a)[2], cer(b)[2], exchange_pred(a, b), r['win_a']))
    dec = [r for r in rows if abs(r[5] - .5) > .05]
    hc = sum((r[2] > r[3]) == (r[5] > .5) for r in dec if r[2] != r[3])
    ties = sum(r[2] == r[3] for r in dec)
    he = sum((r[4] > .5) == (r[5] > .5) for r in dec)
    print(f"Duels: real CER picks winner {hc}/{len(dec)-ties} (ties {ties}); exchange model {he}/{len(dec)}")
    print("Real CER misses:")
    for a, b, ca, cb, p, w in dec:
        if ca != cb and (ca > cb) != (w > .5):
            print(f"  {a} ({ca}) vs {b} ({cb}): sim win for {a} = {w:.2f}")
    print()
    party = sum(cer(t)[2] for t in [KNIGHT, SWASH, BARB])
    orc, ogre, gob = cer(ORC)[2], cer(OGRE)[2], cer(GOBLIN)[2]
    kn = cer(KNIGHT)[2]
    print(f"Party CER {party}; orc {orc}, ogre {ogre}, goblin {gob}, knight {kn}")
    for label, n_mon, cmon, win in [("20 orcs (sim 52%)", 20, orc, .52),
                                    ("17 orcs (sim 76%)", 17, orc, .76),
                                    ("14 orcs (sim 91%)", 14, orc, .91),
                                    ("6 ogres (sim 44%)", 6, ogre, .44),
                                    ("5 ogres (sim 77%)", 5, ogre, .77),
                                    ("4 ogres (sim 96%)", 4, ogre, .96)]:
        print(f"  party vs {label}: N = {party/(n_mon*cmon):.2f}")
    print(f"  knight vs 7 orcs open field (sim 61%): N = {kn/(7*orc):.2f}; corridor 8 orcs (sim 96%): N = {kn/(8*orc):.2f}")
    print(f"  knight vs 8 goblins (sim 100%, goblins can't penetrate): N = {kn/(8*gob):.2f}")
    print(f"  cannon vs tank CER: {cer(CANNON)[2]} vs {cer(TANK)[2]}")
