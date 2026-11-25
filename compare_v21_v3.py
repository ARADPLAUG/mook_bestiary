import random, time
import gurps_sim2 as A, gurps_sim3 as B
random.seed(4); t0 = time.time()
PA = [A.KNIGHT2, A.SWASH2, A.BARB2]; PB = B.PARTY3
print(f"{'encounter':26s} {'v2.1':>6s} {'v3':>6s}  {'v3 rounds':>9s}  {'v3 PC death':>11s}")
for label, a, b, n in [("14 orcs", [A.ORC2]*14, [B.ORC3]*14, 400), ("20 orcs", [A.ORC2]*20, [B.ORC3]*20, 400),
                       ("26 orcs", [A.ORC2]*26, [B.ORC3]*26, 400), ("4 ogres", [A.OGRE2]*4, [B.OGRE3]*4, 400),
                       ("6 ogres", [A.OGRE2]*6, [B.OGRE3]*6, 400), ("8 ogres", [A.OGRE2]*8, [B.OGRE3]*8, 400)]:
    ra = A.run(PA, a, n=n); rb = B.run(PB, b, n=n)
    print(f"party v {label:18s} {ra['win_a']:6.2f} {rb['win_a']:6.2f}  {rb['rounds']:9.1f}  {rb['a_death_any']:11.2f}")
print("\nv3 only:")
for label, b in [("6 wolves (IN 4, pack)", [B.WOLF3]*6), ("10 wolves", [B.WOLF3]*10),
                 ("3 boars (IN 2)", [B.BOAR3]*3), ("5 boars", [B.BOAR3]*5)]:
    rb = B.run(PB, b, n=400)
    print(f"party v {label:24s} win {rb['win_a']:.2f}  rounds {rb['rounds']:.1f}  PC death {rb['a_death_any']:.2f}")
print(f"{time.time()-t0:.0f}s")
