import random, itertools, time
import gurps_sim as S1
import gurps_sim2 as S2
random.seed(3)
N = 1500
t0 = time.time()
print("=== Duels: v1 (torso only, no crit tables) vs v2 ===")
print(f"{'duel':28s} {'v1 win':>7s} {'v2 win':>7s} {'shift':>6s} {'v1 rnds':>8s} {'v2 rnds':>8s}")
b1, b2 = S1.BUILDS, S2.BUILDS2
shifts = []
for (a1, a2), (d1, d2) in itertools.combinations(list(zip(b1, b2)), 2):
    r1 = S1.run([a1], [d1], n=N); r2 = S2.run([a2], [d2], n=N)
    shifts.append(abs(r2['win_a'] - r1['win_a']))
    print(f"{a1.name[:12]+' v '+d1.name[:12]:28s} {r1['win_a']:7.2f} {r2['win_a']:7.2f} "
          f"{r2['win_a']-r1['win_a']:+6.2f} {r1['rounds']:8.1f} {r2['rounds']:8.1f}")
print(f"mean |shift| {sum(shifts)/len(shifts):.3f}; max {max(shifts):.2f}")

print("\n=== Party vs bands ===")
P1 = [S1.KNIGHT, S1.SWASH, S1.BARB]; P2 = [S2.KNIGHT2, S2.SWASH2, S2.BARB2]
for (m1, m2), ks in [((S1.ORC, S2.ORC2), (14, 20, 26, 32)), ((S1.OGRE, S2.OGRE2), (4, 6, 8, 10))]:
    for k in ks:
        r1 = S1.run(P1, [m1] * k, n=800); r2 = S2.run(P2, [m2] * k, n=800)
        print(f"  {k:2d} {m1.name:5s}: v1 win {r1['win_a']:.2f} (PC death {r1['a_death_any']:.2f}) | "
              f"v2 win {r2['win_a']:.2f} (PC death {r2['a_death_any']:.2f}), rounds {r1['rounds']:.0f}->{r2['rounds']:.0f}")

print("\n=== B393 surprise (v2) vs v1 stun model, guaranteed ambush by 6 ogres ===")
OG1 = S1.T(**{**S1.OGRE.__dict__, 'stealth': 30})
OG2 = S2.upgrade(S1.OGRE, tactics='naive', resistant_weapon=True, stealth=30)
PS1 = [S1.T(**{**t.__dict__, 'stealth': 30}) for t in P1]
PS2 = [S2.T2(**{**t.__dict__, 'stealth': 30}) for t in P2]
for label, fn1, fn2 in [
    ("no surprise",        lambda: S1.run(P1, [S1.OGRE]*6, n=1000), lambda: S2.run(P2, [S2.OGRE2]*6, n=1000)),
    ("ogres ambush party", lambda: S1.run(P1, [OG1]*6, n=1000, ambush='B'), lambda: S2.run(P2, [OG2]*6, n=1000, ambush='B')),
    ("party ambushes",     lambda: S1.run(PS1, [S1.OGRE]*6, n=1000, ambush='A'), lambda: S2.run(PS2, [S2.OGRE2]*6, n=1000, ambush='A'))]:
    r1, r2 = fn1(), fn2()
    print(f"  {label:20s}: v1 {r1['win_a']:.2f} | v2 {r2['win_a']:.2f}")
print(f"\n{time.time()-t0:.0f}s")
