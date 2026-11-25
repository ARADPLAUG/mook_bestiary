import random, collections
import gurps_sim3 as S
from gurps_sim import _dist, p_success
ok = True
def check(name, got, want):
    global ok
    good = got == want; ok &= good
    print(f"  {'PASS' if good else 'FAIL'}  {name}: got {got}, want {want}")

print("Policy table")
mk = lambda **kw: S.T3('X', 10, 10, 10, 10, 10, 10, 10, 10, 5.0, 5, 12, 1, 0, 'imp', parry=9, dodge=8, **kw)
check("IN 0 mindless, no retreat", (S.policy(mk(IN=0))['name'], S.policy(mk(IN=0))['retreat']), ('mindless', False))
check("IN 4 weighs options", S.policy(mk(IN=4))['chooser'], 'ev')
check("IN 5 gets Feint", 'feint' in S.policy(mk(IN=5))['menu'], True)
check("IN 4 lacks Feint", 'feint' in S.policy(mk(IN=4))['menu'], False)
check("IN 6+ gets Ruse/Beat/Rapid", all(o in S.policy(mk(IN=12))['menu'] for o in ('ruse', 'beat', 'rapid')), True)
check("AR 3 -> natural weapons", mk(AR=3).natural, True)
check("AR 5 -> real weapons", mk(AR=5).natural, False)
check("PR 3 -> torso only", S.locs_for(mk(PR=3, IN=12)), ('torso',))
check("PR 5 -> no worse than -3", min(S.PEN[l] for l in S.locs_for(mk(PR=5, IN=12))), -3)
check("PR 12 impaler can aim at eyes", 'eye' in S.locs_for(mk(PR=12, IN=12)), True)
check("IN 4 'obvious' spots only", set(S.locs_for(mk(PR=12, IN=4))) <= S.OBVIOUS, True)
check("PR 3 cannot Deceptive Attack", S.can_deceive(mk(PR=3, IN=12)), False)
check("CH 4 coordinates, CH 3 does not", (S.coordinates(mk(CH=4)), S.coordinates(mk(CH=3))), (True, False))

print("\nFeint Quick Contest expectation vs Monte Carlo")
random.seed(3)
for a, d in [(14, 12), (16, 16), (12, 15)]:
    mc = sum(S.roll_contest(a, d) for _ in range(60000)) / 60000
    check(f"skill {a} vs {d}: E[penalty] {S.contest_penalty(a, d):.3f} ~ MC {mc:.3f}",
          abs(mc - S.contest_penalty(a, d)) < 0.05, True)

print("\nDefence profiles")
k = S.C3(S.KNIGHT3, 0, 0); o = S.C3(S.ORC3, 1, 0)
base = k.defense_value(o)[1]
check("All-Out Attack -> no defence", k.defense_value(o, profile='aoa'), (None, None))
kind, v = k.defense_value(o, profile='committed')
check("Committed: no parry, -2, no retreat", (kind != 'parry', v <= base - 2), (True, True))
check("Defensive Attack: +1", k.defense_value(o, profile='defensive')[1], base + 1)
check("All-Out Defense: +2", k.defense_value(o, profile='aod')[1], base + 2)
check("Telegraphic: +2 to defend", k.defense_value(o, telegraphic=True)[1], base + 2)

print("\nLimiting Multiple Dodges (MA123)")
dodger = S.C3(S.T3('D', 10, 10, 10, 10, 10, 10, 10, 10, 6.0, 5, 12, 1, 0, 'cr', dodge=10, IN=10), 0, 0)
vals = []
for _ in range(3):
    vals.append(dodger.defense_value(o, mutate=True)[1])
check("dodges 13 (retreat), 9, 8", vals, [13, 9, 8])
wmd = S.C3(S.T3('W', 10, 10, 10, 10, 10, 10, 10, 10, 6.0, 5, 12, 1, 0, 'cr', dodge=10, IN=10, wm=True), 0, 0)
check("Weapon Master exempt", [wmd.defense_value(o, mutate=True)[1] for _ in range(3)], [13, 10, 10])

print("\nAccumulated Wounds (B420)")
random.seed(1)
v = S.C3(S.upgrade3(S.ORC, HP=12, HT=20, IN=9, CO=11, PR=11, AR=9, CH=9), 1, 0)
S.random.random = lambda: 0.1          # always weapon arm
for inj in (3, 3, 3):
    v.take(inj, 'arm')
import importlib; importlib.reload(S.random) if False else None
check("three 3-pt arm hits on HP 12 cripple at total > 6, excess lost",
      (v.acc[('arm', 'a')], ('arm', 'a') in v.crippled, v.weapon_arm, v.hp), (7, True, True, 5))
v.take(5, 'arm')
check("further injury to a crippled arm is ignored", v.hp, 5)
random.random = random.Random().random
S.random.random = random.random

print("\nRealistic Injury, partial injuries (MA136)")
w = S.C3(S.upgrade3(S.ORC, HP=15, HT=10, IN=9, CO=11, PR=11, AR=9, CH=9), 1, 0)
S.C3.NOW = 1; w.wounds = [(1, 'torso', None, 8)]
S.C3.NOW = 20; w.update_partial_injury(); early = w.pi_atk
S.C3.NOW = 21; w.update_partial_injury()
check("torso injury 8/15 (> HP/2): none before 2xHT s, then -2", (early, w.pi_atk, w.pi_parry), (0, 2, 1))
w.wounds = [(1, 'arm', 'a', 6)]; w.update_partial_injury()
check("weapon arm 6/15 (> HP/3): Will roll, -5 on success", (w.pi_atk, w.arm_will), (5, True))
w.wounds = [(1, 'leg', 'a', 4)]; w.update_partial_injury()
check("leg 4/15 (> HP/5): Dodge -1", w.pi_dodge, 1)
hp = S.C3(S.upgrade3(S.ORC, HP=15, HT=10, HPT=True, IN=9, CO=11, PR=11, AR=9, CH=9), 1, 0)
hp.wounds = [(1, 'torso', None, 11)]; hp.update_partial_injury()
check("High Pain Threshold halves -3 to -1", hp.pi_atk, 1)

print("\nTelegraphic crit range uses unboosted skill")
loc, da, ev_t = S.strike_ev(S.KNIGHT3, S.ORC3, 11, None, 0, True)
check("skill 11 telegraphic crit chance = 3-4 only", S.p_crit_at(11), sum(_dist[3:5]) / 216)

print("\nBehaviour sanity (500 fights each)")
random.seed(8)
tr = []
for _ in range(60): S.fight(S.PARTY3, [S.ORC3] * 8, trace=tr)
moves = collections.Counter(o for _, n, o, _ in tr if n.startswith('Orc'))
print("   orc maneuver mix vs party:", dict(moves.most_common(8)))
tr = []
for _ in range(60): S.fight(S.PARTY3, [S.BOAR3] * 3, trace=tr)
check("IN 2 boar never Feints or Evaluates",
      any(o in ('feint', 'evaluate') for _, n, o, _ in tr if n.startswith('Boar')), False)
r = S.run(S.PARTY3, [S.ORC3] * 20, n=200)
check(f"party v 20 orcs resolves (timeouts {r['timeout']:.2f}, rounds {r['rounds']:.0f})", r['timeout'] < 0.02, True)
print(f"\n{'ALL PASS' if ok else 'SOME FAILURES'}")
