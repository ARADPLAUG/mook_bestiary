import random, itertools
from gurps_sim import *

random.seed(42)
N = 3000

def spearman(x, y):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v)
        for k, i in enumerate(o): r[i] = k
        return r
    rx, ry = rank(x), rank(y); n = len(x)
    return 1 - 6 * sum((a - b) ** 2 for a, b in zip(rx, ry)) / (n * (n * n - 1))

print("=== 1. Duel round-robin: does an additive rating predict winners? ===")
rows = []
for a, b in itertools.combinations(BUILDS, 2):
    r = run([a], [b], n=N)
    rows.append((a.name, b.name, proxy_rating(a) - proxy_rating(b), exchange_pred(a, b), r['win_a'], r['rounds']))
hit_proxy = sum((d > 0) == (w > 0.5) for _, _, d, _, w, _ in rows if abs(w - 0.5) > 0.05)
hit_exch = sum((p > 0.5) == (w > 0.5) for _, _, _, p, w, _ in rows if abs(w - 0.5) > 0.05)
decisive = sum(abs(w - 0.5) > 0.05 for *_, w, _ in rows)
print(f"pairs={len(rows)} decisive={decisive}")
print(f"additive proxy picks winner: {hit_proxy}/{decisive}")
print(f"matchup-aware exchange model picks winner: {hit_exch}/{decisive}")
print(f"Spearman(proxy diff, sim win%) = {spearman([r[2] for r in rows],[r[4] for r in rows]):.2f}")
print(f"Spearman(exchange pred, sim win%) = {spearman([r[3] for r in rows],[r[4] for r in rows]):.2f}")
print("\nAll pairs where the additive proxy picks the wrong winner:")
for a, b, d, p, w, rd in rows:
    if abs(w - 0.5) > 0.05 and (d > 0) != (w > 0.5):
        print(f"  {a} vs {b}: proxy diff {d:+.1f}, exch pred {p:.2f}, sim win {w:.2f}")
print("\nSelected duels:")
for a, b, d, p, w, rd in rows:
    if {a, b} in ({'GlassCannon', 'Tank'}, {'Spearman', 'Ogre'}, {'Knight', 'Swashbuckler'},
                  {'Knight', 'Ogre'}, {'Barbarian', 'Knight'}):
        print(f"  {a} vs {b}: proxy diff {d:+.1f}, exch {p:.2f}, sim win {w:.2f}, avg rounds {rd:.1f}")

print("\n=== 2. Equal-rating glass cannon vs tank against common opponents ===")
for opp in [[KNIGHT], [OGRE], [ORC] * 3, [BARB]]:
    rc = run([CANNON], opp, n=N); rt = run([TANK], opp, n=N)
    nm = f"{len(opp)}x{opp[0].name}"
    print(f"  vs {nm:10s}: cannon win {rc['win_a']:.2f} (death {rc['a_death_any']:.2f}) | "
          f"tank win {rt['win_a']:.2f} (death {rt['a_death_any']:.2f})")

print("\n=== 3. Swarms and thresholds: Knight vs k fodder ===")
print(f"  Knight proxy {proxy_rating(KNIGHT)}, Orc {proxy_rating(ORC)}, Goblin {proxy_rating(GOBLIN)}")
swarm = {}
for foe in (ORC, GOBLIN):
    for cap in (3, 99):
        line = []
        for k in range(1, 9):
            r = run([KNIGHT], [foe] * k, n=1500, cap=cap)
            line.append(r['win_a']); swarm[(foe.name, cap, k)] = r
        print(f"  vs {foe.name} cap={cap:2d}: " + " ".join(f"{k}:{w:.2f}" for k, w in enumerate(line, 1)))
print(f"  Linear-sum parity point: {proxy_rating(KNIGHT)/proxy_rating(ORC):.1f} orcs, "
      f"{proxy_rating(KNIGHT)/proxy_rating(GOBLIN):.1f} goblins")
print(f"  Expected injury/turn goblin->knight: {exp_injury(GOBLIN, KNIGHT):.3f}")

print("\n=== 4. Surprise ===")
PARTY = [KNIGHT, SWASH, BARB]
curve = {}
for k in range(10, 31):
    curve[k] = run(PARTY, [ORC] * k, n=1500)
K = min(curve, key=lambda k: abs(curve[k]['win_a'] - 0.5))
print("  Party win vs band size: " + " ".join(f"{k}:{curve[k]['win_a']:.2f}" for k in curve))
print(f"  Band size for ~50%: {K} orcs (party proxy sum {sum(map(proxy_rating, PARTY))}, band proxy {K*proxy_rating(ORC)})")
def equiv_band(w):
    return min(curve, key=lambda k: abs(curve[k]['win_a'] - w))
for label, amb in [('rolled, orcs ambush', 'B'), ('rolled, party ambushes', 'A')]:
    r = run(PARTY, [ORC] * K, n=N, ambush=amb)
    print(f"  {label:24s}: surprise achieved {r['surprise_rate']:.2f}, party win {r['win_a']:.2f}")
ORC_SNEAK = T(**{**ORC.__dict__, 'stealth': 30})
PARTY_SNEAK = [T(**{**t.__dict__, 'stealth': 30}) for t in PARTY]
rb = run(PARTY, [ORC] * K, n=N)
rf1 = run(PARTY, [ORC_SNEAK] * K, n=N, ambush='B')
rf2 = run(PARTY_SNEAK, [ORC] * K, n=N, ambush='A')
Nr = rb['rounds']
print(f"  baseline            : party win {rb['win_a']:.2f}, PC death {rb['a_death_any']:.2f}, rounds {Nr:.1f}")
print(f"  guaranteed orc ambush  : party win {rf1['win_a']:.2f}, PC death {rf1['a_death_any']:.2f} -> same as ~{equiv_band(rf1['win_a'])} orcs without surprise")
print(f"  guaranteed party ambush: party win {rf2['win_a']:.2f}, PC death {rf2['a_death_any']:.2f} -> same as ~{equiv_band(rf2['win_a'])} orcs without surprise")
print(f"  1/N heuristic predicted: free round worth ~{1/Nr:.0%} of OR (~{K*1/Nr:.1f} orcs)")

print("\n  Short, lethal fight: party vs ogres, guaranteed ambush either way")
OGRE_SNEAK = T(**{**OGRE.__dict__, 'stealth': 30})
for k in (4, 5, 6):
    b = run(PARTY, [OGRE] * k, n=N); o = run(PARTY, [OGRE_SNEAK] * k, n=N, ambush='B')
    p = run(PARTY_SNEAK, [OGRE] * k, n=N, ambush='A')
    print(f"  {k} ogres: base win {b['win_a']:.2f} (rounds {b['rounds']:.1f}, 1/N={1/b['rounds']:.0%}) | "
          f"ogres ambush {o['win_a']:.2f}, PC death {b['a_death_any']:.2f}->{o['a_death_any']:.2f} | party ambush {p['win_a']:.2f}")

print("\n  Weakest-link Stealth: P(side achieves surprise) by group composition")
for name, grp in [('Knight+Swash+Barb', PARTY), ('Swash+Barb (knight stays back)', [SWASH, BARB]), ('Swash alone', [SWASH])]:
    r = run(grp, [ORC] * 5, n=2000, ambush='A')
    print(f"    party {name:32s} vs 5 orcs: {r['surprise_rate']:.2f}")
for k in (1, 3, 6, 12):
    r = run(PARTY, [GOBLIN] * k, n=2000, ambush='B')
    print(f"    {k:2d} goblins (Stealth 13) ambushing party: {r['surprise_rate']:.2f}")
print("  Observer count: P(3 goblins surprise the watchers)")
for grp in ([KNIGHT], [KNIGHT, BARB], [KNIGHT, BARB, SWASH]):
    r = run(grp, [GOBLIN] * 3, n=2000, ambush='B')
    print(f"    {len(grp)} watcher(s): {r['surprise_rate']:.2f}")

print("\n=== 5. Variance: same win rate, different lethality ===")
cands = []
for k in range(4, 8):
    cands.append((f"{k} ogre(s)", run(PARTY, [OGRE] * k, n=N)))
for k in range(14, 30, 3):
    cands.append((f"{k} orcs", run(PARTY, [ORC] * k, n=N)))
for nm, r in cands:
    print(f"  {nm:10s}: party win {r['win_a']:.2f}, P(any PC dies) {r['a_death_any']:.2f}, PCs down {r['a_down_mean']:.2f}")
