import math, random, statistics
from gurps_sim import *
from real_cer import cer
from hotms import hotms, extension

random.seed(23)
N = 2500
PARTY = [KNIGHT, SWASH, BARB]

print("=== A. N-bands: CER vs HotMS, same simulated encounters ===")
pc, ph = sum(cer(t)[2] for t in PARTY), sum(hotms(t) for t in PARTY)
print(f"party: CER {pc}, HotMS {ph:.1f}")
enc = [("22 orcs", [ORC]*22), ("20 orcs", [ORC]*20), ("17 orcs", [ORC]*17), ("14 orcs", [ORC]*14),
       ("7 ogres", [OGRE]*7), ("6 ogres", [OGRE]*6), ("5 ogres", [OGRE]*5), ("4 ogres", [OGRE]*4)]
print(f"{'encounter':10s} {'sim win':>8s} {'N(CER)':>7s} {'N(HotMS)':>9s}")
data = []
for nm, foes in enc:
    r = run(PARTY, foes, n=N)
    nc = pc / sum(cer(t)[2] for t in foes)
    nh = ph / sum(hotms(t) for t in foes)
    data.append((nm, r['win_a'], nc, nh))
    print(f"{nm:10s} {r['win_a']:8.2f} {nc:7.2f} {nh:9.2f}")
# consistency: how far apart are the orc-parity and ogre-parity N values?
def interp(pairs, target=0.5):
    pairs = sorted(pairs, key=lambda p: p[0])
    for (w1,n1),(w2,n2) in zip(pairs, pairs[1:]):
        if w1 <= target <= w2:
            f = (target-w1)/(w2-w1); return n1 + f*(n2-n1)
    return None
for idx, label in ((2,'CER'), (3,'HotMS')):
    orc = interp([(d[1], d[idx]) for d in data if 'orc' in d[0]])
    ogre = interp([(d[1], d[idx]) for d in data if 'ogre' in d[0]])
    print(f"  {label}: N at 50% win = {orc:.2f} (orcs) vs {ogre:.2f} (ogres); "
          f"inconsistency factor {max(orc,ogre)/min(orc,ogre):.2f}x")

print("\n=== B. Does sqrt(HP) help or hurt? HP-heavy vs skill-heavy foes ===")
for nm, foes in [("4 ogres (HP 25 ea)", [OGRE]*4), ("14 orcs (HP 13 ea)", [ORC]*14)]:
    tot_hp = sum(t.HP for t in foes)
    print(f"  {nm}: total HP {tot_hp}, CER sum {sum(cer(t)[2] for t in foes)}, "
          f"HotMS sum {sum(hotms(t) for t in foes):.1f}")
print("  -> sqrt(HP-10) discounts the big-HP monster MORE, and the sim says ogres are")
print("     MORE dangerous per rating point than orcs, so the sqrt moves the wrong way here.")

print("\n=== C. Austerity multiplier: does 1/50 vs 1/10 change any ranking? ===")
for a in (1.0, 0.1, 0.02):
    vals = [hotms(t, austerity=a) for t in BUILDS]
    order = [BUILDS[i].name for i in sorted(range(len(vals)), key=lambda i: -vals[i])]
    print(f"  austerity x{a}: ratio party/20orcs = "
          f"{sum(hotms(t,a) for t in PARTY)/sum(hotms(ORC,a) for _ in range(20)):.3f}; order identical: "
          f"{order == [BUILDS[i].name for i in sorted(range(len(vals)), key=lambda i: -hotms(BUILDS[i]))]}")

print("\n=== D. sqrt of a negative: HP < 10 creatures ===")
FRAIL = T('Frail', 8, 12, 10, 10, 6, 10, 10, 10, 5.5, 5, 12, 1, 0, 'cut', parry=9, dodge=8, DR=0)
for mode in ('clamp', 'signed'):
    print(f"  {mode:7s}: goblin(HP 9) {hotms(GOBLIN, sqrt_mode=mode):.1f}, frail(HP 6) {hotms(FRAIL, sqrt_mode=mode):.1f}")
print("  (the post only says 'take a square root'; HP<10 gives a negative radicand -- undefined)")

print("\n=== E. The extension's Per/Stealth terms vs simulated surprise ===")
print("  Additive per-creature awareness bonus vs actual P(surprise):")
for k in (1, 3, 6, 12):
    r = run(PARTY, [GOBLIN]*k, n=2000, ambush='B')
    bonus = sum(extension(GOBLIN) for _ in range(k))
    print(f"   {k:2d} goblins: extension adds {bonus:5.1f} TS total, P(surprise) {r['surprise_rate']:.2f}")
print("  Party ambush chance by composition (extension gives party a FIXED total):")
for nm, grp in [("Knight+Swash+Barb", PARTY), ("Swash+Barb", [SWASH, BARB]), ("Swash alone", [SWASH])]:
    r = run(grp, [ORC]*5, n=2000, ambush='A')
    print(f"   {nm:18s}: extension sum {sum(extension(t) for t in grp):5.1f}, P(surprise) {r['surprise_rate']:.2f}")

print("\n=== F. Scenario weighting: is the awareness term worth more in short fights? ===")
PARTY_SNEAK = [T(**{**t.__dict__, 'stealth': 30}) for t in PARTY]
for nm, foes in [("20 orcs (long grind)", [ORC]*20), ("5 ogres (short/lethal)", [OGRE]*5)]:
    base = run(PARTY, foes, n=N)
    amb = run(PARTY_SNEAK, foes, n=N, ambush='A')
    print(f"  {nm:24s}: rounds {base['rounds']:5.1f}, win {base['win_a']:.2f} -> {amb['win_a']:.2f} "
          f"(+{100*(amb['win_a']-base['win_a']):.0f} pts)")
