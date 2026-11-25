import random, time
import gurps_sim2_pre_rulings as A
import gurps_sim2 as B
random.seed(4); t0 = time.time()
PA = [A.KNIGHT2, A.SWASH2, A.BARB2]; PB = [B.KNIGHT2, B.SWASH2, B.BARB2]
print(f"{'encounter':34s} {'before':>7s} {'after':>7s}")
def row(label, fa, fb):
    ra, rb = fa(), fb()
    print(f"{label:34s} {ra['win_a']:7.2f} {rb['win_a']:7.2f}")
for k in (14, 20, 26):
    row(f"party v {k} orcs", lambda: A.run(PA, [A.ORC2]*k, n=800), lambda: B.run(PB, [B.ORC2]*k, n=800))
for k in (4, 6, 8):
    row(f"party v {k} ogres", lambda: A.run(PA, [A.OGRE2]*k, n=800), lambda: B.run(PB, [B.OGRE2]*k, n=800))
oa = A.upgrade(A.OGRE, tactics='naive', resistant_weapon=True, stealth=30)
ob = B.upgrade(B.OGRE, tactics='naive', resistant_weapon=True, stealth=30)
psa = [A.T2(**{**t.__dict__, 'stealth': 30}) for t in PA]
psb = [B.T2(**{**t.__dict__, 'stealth': 30}) for t in PB]
row("6 ogres ambush party", lambda: A.run(PA, [oa]*6, n=1500, ambush='B'), lambda: B.run(PB, [ob]*6, n=1500, ambush='B'))
row("party ambushes 6 ogres", lambda: A.run(psa, [A.OGRE2]*6, n=1500, ambush='A'), lambda: B.run(psb, [B.OGRE2]*6, n=1500, ambush='A'))
print("\nCowardice (after rulings only): party v orcs with self-control 12")
for k in (20, 26, 32):
    plain = B.run(PB, [B.ORC2]*k, n=800)
    cw = B.run(PB, [B.upgrade(B.ORC, tactics='basic', cowardice=12)]*k, n=800)
    print(f"  {k} orcs: brave {plain['win_a']:.2f} | cowardly {cw['win_a']:.2f} (mean fled {cw['fled_b']:.1f})")
print(f"{time.time()-t0:.0f}s")
