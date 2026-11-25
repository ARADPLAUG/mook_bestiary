import random, collections
from gurps_sim2 import *
from gurps_sim2 import _dist

ok = True
def check(name, got, want):
    global ok
    good = got == want
    ok &= good
    print(f"  {'PASS' if good else 'FAIL'}  {name}: got {got}, want {want}")

print("B550 Size and Speed/Range Table")
check("Erin: 40 yd + Move 15 = 55 yd -> rounds to 70", speed_range_mod(55), -9)
check("dragon 6 yd long -> 7 yd -> SM", size_modifier(6), 3)
check("Erin's net modifier", speed_range_mod(55) + size_modifier(6), -6)
for yd, want in [(2, 0), (3, -1), (5, -2), (7, -3), (10, -4), (15, -5), (20, -6), (30, -7),
                 (50, -8), (70, -9), (100, -10), (150, -11), (200, -12), (1000, -16),
                 (1760, -18), (200000, -30)]:
    check(f"range {yd} yd", speed_range_mod(yd), want)
for yd, want in [(2, 0), (3, 1), (4, 2), (10, 4), (1.5, -1), (1, -2)]:
    check(f"SM {yd} yd", size_modifier(yd), want)

print("\nB348 critical thresholds")
check("18 always crit fail at skill 20", crit_fail(18, 20), True)
check("17 crit fail at skill 15", crit_fail(17, 15), True)
check("17 NOT crit fail at skill 16", crit_fail(17, 16), False)
check("16 crit fail at skill 6", crit_fail(16, 6), True)
check("15 crit fail at skill 5", crit_fail(15, 5), True)
check("5 crit success at 15", crit_success(5, 15), True)
check("5 not crit success at 14", crit_success(5, 14), False)
check("6 crit success at 16", crit_success(6, 16), True)

print("\nB16 thrust damage")
for st, want in [(8, (1, -3)), (10, (1, -2)), (11, (1, -1)), (13, (1, 0)), (17, (1, 2)),
                 (19, (2, -1)), (21, (2, 0)), (27, (3, -1)), (35, (4, -1)), (37, (4, 0))]:
    check(f"thr ST {st}", thrust(st), want)

print("\nB399 hit locations")
check("skull DR adds 2", dr_at(KNIGHT2, 'skull'), KNIGHT2.DR + 2)
check("eye unarmoured by default", dr_at(KNIGHT2, 'eye'), 0)
check("skull x4 for cutting", wound_mult('skull', 'cut'), 4.0)
check("vitals x3 impaling", wound_mult('vitals', 'imp'), 3.0)
check("neck x2 cutting", wound_mult('neck', 'cut'), 2.0)
check("neck x1.5 crushing", wound_mult('neck', 'cr'), 1.5)
check("arm impaling reduced to x1", wound_mult('arm', 'imp'), 1.0)
check("arm cutting stays x1.5", wound_mult('arm', 'cut'), 1.5)
check("vitals not targetable by cutting", 'vitals' in allowed_locations('cut'), False)
check("eye targetable by impaling", 'eye' in allowed_locations('imp'), True)
check("limb cap HP 16 (> HP/2 -> 9)", injury_cap('arm', 16), 9)
check("hand cap HP 15 (> HP/3 -> 6)", injury_cap('hand', 15), 6)
check("cripple arm at 9/16", cripples('arm', 9, 16), True)
check("no cripple arm at 8/16", cripples('arm', 8, 16), False)

print("\nPosture turns from the corrected CO table")
check("CO 1 -> 3 maneuvers", posture_turns(upgrade(ORC, CO=1)), 3)
check("CO 2 -> 2 maneuvers", posture_turns(upgrade(ORC, CO=2)), 2)
check("CO 3+ -> 1", posture_turns(upgrade(ORC, CO=3)), 1)

print("\nCritical tables fire at the right frequencies (3d6 odds)")
random.seed(1)
N = 200000
cnt = collections.Counter(r3d6() for _ in range(N))
worst = max(abs(cnt[k] / N - _dist[k] / 216) for k in range(3, 19))
check("3d6 generator within 0.3% of exact odds", worst < 0.003, True)

print(f"\n{'ALL PASS' if ok else 'SOME FAILURES'}")

print("\nLocation choices (attacker -> defender: location, Deceptive level, expected injury per attack)")
for a in (KNIGHT2, SWASH2, BARB2, CANNON2, ORC2, OGRE2):
    for d in (KNIGHT2, ORC2, OGRE2):
        if a is d: continue
        loc, da, ev = choose_attack(a, d)
        print(f"  {a.name:12s} -> {d.name:7s}: {loc:6s} DA{da}  E[inj] {ev:5.2f}  ({a.tactics})")

# ======================================================================= v2.1 rulings
import gurps_sim2 as G
print("\nv2.1 rulings")
random.seed(11)

# 1. Defence critical failure -> attacker scores a critical hit
seen = {'crit_via_defence': 0}
orig = G.resolve_hit
def spy(a, d, loc, crit):
    if crit: seen['crit_via_defence'] += 1
G.resolve_hit = spy
att = upgrade(ORC, skill=30, tactics='naive')        # always succeeds, never crits on 5/6? (skill 30: 5,6 crit)
dfn = upgrade(ORC, dodge=1, parry=0, block=0)         # defence 1+3 retreat = 4 -> crit fail on 14+
N2 = 20000; base_crits = 0
for _ in range(N2):
    a_, d_ = G.C(att, 0, 0), G.C(dfn, 1, 0)
    G.attack(a_, d_)
G.resolve_hit = orig
p_att_crit = sum(_dist[3:7]) / 216                    # attacker crits on 3-6 at skill 30
p_def_cf = sum(_dist[r] for r in range(3, 19) if G.crit_fail(r, 4)) / 216
want = p_att_crit + (1 - p_att_crit) * p_def_cf
check(f"defence crit fail converts to crit hit (rate ~{want:.3f})",
      abs(seen['crit_via_defence'] / N2 - want) < 0.01, True)

# 2. Morale: Cowardice (6) fails ~90.7% on the first hit; (15) ~4.6%
for sc in (6, 15):
    coward = upgrade(ORC, cowardice=sc, tactics='basic')
    res = [G.fight([KNIGHT2], [coward]) for _ in range(3000)]
    fled = sum(r['fled'][1] for r in res) / len(res)
    p_first = 1 - p_success(sc)
    # flees on first hit, or (if it held) on dropping below 1/3 HP while still conscious
    check(f"Cowardice {sc}: flees at least the first-hit rate {p_first:.3f} (got {fled:.3f})",
          fled >= p_first - 0.03 and fled <= 1 - (1 - p_first) ** 2 + 0.03, True)
plain = [G.fight([KNIGHT2], [ORC2]) for _ in range(500)]
check("no Cowardice: nobody flees", sum(r['fled'][1] for r in plain), 0)
pcs_coward = [G.fight([upgrade(KNIGHT, cowardice=6)], [ORC2]) for _ in range(500)]
check("Cowardice on the PC side is ignored (enemies only)", sum(r['fled'][0] for r in pcs_coward), 0)

# 3. B420: a non-major head hit that causes shock forces an UNMODIFIED knockdown roll
calls = []
c = G.C(upgrade(ORC, HP=13, HT=11), 1, 0)
orig_kd = G.C.knockdown_roll
G.C.knockdown_roll = lambda self, loc, major: calls.append((loc, major))
c.take(3, 'skull')                    # 3 injury: not major (<= 6.5), causes shock
c.take(3, 'torso')                    # torso, not major -> no roll
c2 = G.C(upgrade(ORC, HP=13, HT=11), 1, 0); c2.take(7, 'face')   # major face wound
hpt = G.C(upgrade(ORC, HP=13, HPT=True), 1, 0); hpt.take(3, 'skull')  # HPT: no shock -> no roll
G.C.knockdown_roll = orig_kd
check("head hit causing shock -> roll, no modifier", calls[0], ('skull', False))
check("non-major torso hit -> no roll; major face wound -> modified roll", calls[1], ('face', True))
check("High Pain Threshold: non-major head hit -> no roll", len(calls), 2)

# 4. B419: failing the -1xHP death roll by 1-2 leaves the character out but alive
random.seed(5)
outcomes = collections.Counter()
for _ in range(20000):
    c = G.C(upgrade(ORC, HP=10, HT=10), 1, 0)
    c.take(20, 'torso')               # straight to -10 = -1xHP
    outcomes['dead' if c.dead else ('out' if c.out else 'up')] += 1
# HT 10: pass on <=10 (50%); fail by 1-2 (11,12) = 52/216; worse = rest.  Knockdown roll can also KO.
p_mortal = (_dist[11] + _dist[12]) / 216
check(f"some -1xHP failures are mortal wounds, not deaths (~{p_mortal:.2f} at most extra 'out')",
      outcomes['out'] > 0 and outcomes['dead'] / 20000 < 1 - 0.5 - p_mortal + 0.02, True)

# 5. B393: all-CR victims are surprised only if the ambushers win initiative
random.seed(9)
amb = [upgrade(ORC, stealth=40)] * 3
vic = [upgrade(KNIGHT, CR=True, Per=3)]
rate = G.run(vic, amb, n=4000, ambush='B')['surprise_rate']
# victims: leader CR +2, IQ 10 vs orc IQ 9 -> +1; ambushers: no CR, no bonus.  Need 1d > 1d+3.
p = sum(1 for x in range(1, 7) for y in range(1, 7) if x > y + 3) / 36
check(f"Combat Reflexes victims surprised only when they lose initiative (~{p:.3f})",
      abs(rate - p) < 0.02, True)
novic = [upgrade(KNIGHT, CR=False, Per=3)]
check("victims without Combat Reflexes always totally surprised",
      G.run(novic, amb, n=1000, ambush='B')['surprise_rate'], 1.0)

print(f"\n{'ALL PASS' if ok else 'SOME FAILURES'}")
