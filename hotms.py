"""HotMS (per the three differences the Eggplant post reports) + AngularAngel's
comment extension, tested against the simulator. NOTE: Pyramid 3/84 not in hand;
HotMS is reconstructed as CER with (a) Move-5, (b) sqrt(HP-10), (c) austerity mult."""
import math, random, itertools, statistics
from gurps_sim import *
from real_cer import cer

def hotms(t, austerity=1.0, sqrt_mode='clamp'):
    if t.attacks > 1:
        atk = (t.skill - t.atk_pen - 10) * t.attacks
    else:
        atk = t.skill - 10
    if t.name in {'Swashbuckler'}: atk += 3
    base = math.ceil(t.dice * 3.5 + t.add)
    mult = {'cut': 1.5, 'imp': 2.0, 'cr': 1.0, 'pi': 1.0}[t.dtype]
    OR = atk + math.ceil(base * mult) + (t.FP - 10) + (t.move - 5)   # diff 1: -5
    ad = max(2*(t.dodge-8), t.parry-8+(1 if t.name in {'Swashbuckler'} else 0), t.block-8)
    h = t.HP - 10                                                     # diff 2: sqrt
    if sqrt_mode == 'clamp':
        hp = math.sqrt(h) if h > 0 else h
    else:  # signed
        hp = math.copysign(math.sqrt(abs(h)), h)
    PR = ad + math.ceil(t.DR) + (t.HT-10) + (2 if t.HPT else 0) + hp + (t.Will-10) + (1 if t.CR else 0)
    return max(1, (OR + PR) * austerity)

def extension(t, scenario=1.0):
    """AngularAngel's added categories that my builds can express.
    Move: +1/level above 10 in Stealth etc. Perception: Per-10 +1/level above 10
    in Observation/Search/etc. (skills I don't track). Scenario weight applied to
    the awareness terms only."""
    move_extra = max(0, t.stealth - 10)
    per_extra = (t.Per - 10)
    return scenario * (move_extra + per_extra)

if __name__ == '__main__':
    random.seed(11)
    print(f"{'build':13s} {'CER':>5s} {'HotMS':>6s} {'+ext':>6s}   HP term CER->HotMS")
    for b in BUILDS:
        c = cer(b)[2]; h = hotms(b); e = h + extension(b)
        print(f"{b.name:13s} {c:5d} {h:6.1f} {e:6.1f}   {b.HP-10:+d} -> {math.sqrt(max(0,b.HP-10)) if b.HP>10 else b.HP-10:+.2f}")

    print("\n-- Duels: which rating picks the winner? --")
    rows = []
    for a, b in itertools.combinations(BUILDS, 2):
        r = run([a], [b], n=2500)
        rows.append((a, b, r['win_a']))
    dec = [(a,b,w) for a,b,w in rows if abs(w-.5) > .05]
    def score(f, name):
        hit = tot = 0
        for a, b, w in dec:
            va, vb = f(a), f(b)
            if va == vb: continue
            tot += 1; hit += ((va > vb) == (w > .5))
        print(f"  {name:28s} {hit}/{tot}")
    score(lambda t: cer(t)[2], "CER (It's a Threat!)")
    score(lambda t: hotms(t), "HotMS")
    score(lambda t: hotms(t)+extension(t), "HotMS + extension")
