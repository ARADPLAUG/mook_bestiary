"""
Simplified GURPS 4e melee Monte Carlo simulator.
Purpose: test additive threat ratings (CER-style) and the para-combat heuristics
(surprise via Stealth vs Per) against simulated outcomes.

Rules modelled (simplified):
- 3d6 success: roll <= min(eff,16) or roll <= 4. Crit hit on 3-4, 5 if eff>=15, 6 if eff>=16 (no defense).
- Deceptive Attack: attacker trades -2 skill per -1 defense, keeping net skill ~14+.
- Active defenses: best of Dodge / Parry / Block. Retreat bonus on first defense each turn
  (+3 Dodge, +3 fencing Parry, +1 other Parry/Block). Multiple parries -4 (-2 fencing). One block/turn.
- Damage vs DR, wounding multipliers (cut x1.5, imp x2, cr/pi x1), torso hits only.
- Shock (max -4, none with HPT), major wound -> HT roll or stunned, half Dodge below 1/3 HP.
- At HP<=0: HT roll each turn to stay conscious; death checks at each -HP multiple; dead at -5xHP.
- Engagement cap: max N distinct melee attackers per defender per round.
- Surprise: Quick Contest, ambushers' WORST Stealth margin vs defenders' BEST Per margin (DF16/DFRPG style).
  Losers are mentally stunned: Do Nothing, -4 defenses, IQ roll (+6 CR, +1/turn cumulative) to recover.
Not modelled: hit locations, crit tables, ranged combat, movement/terrain, morale, magic, feints, AOA.
"""
import random, math, statistics
from dataclasses import dataclass

def r3d6():
    return random.randint(1, 6) + random.randint(1, 6) + random.randint(1, 6)

_dist = [0] * 19
for a in range(1, 7):
    for b in range(1, 7):
        for c in range(1, 7):
            _dist[a + b + c] += 1

def p_success(x):
    """P(3d6 success) vs effective level x (3-4 always succeed, 17-18 always fail)."""
    x = min(x, 16)
    return sum(_dist[3:max(x, 4) + 1]) / 216

def succ(roll, eff):
    return roll <= 4 or roll <= min(eff, 16)

MULT = {'cut': 1.5, 'imp': 2.0, 'cr': 1.0, 'pi': 1.0}

@dataclass
class T:
    name: str
    ST: int; DX: int; IQ: int; HT: int; HP: int; Will: int; Per: int; FP: int
    speed: float; move: int
    skill: int; dice: int; add: int; dtype: str
    attacks: int = 1; atk_pen: int = 0
    parry: int = 0; block: int = 0; dodge: int = 8
    fencing: bool = False
    DR: int = 0; CR: bool = False; HPT: bool = False
    stealth: int = 10

class C:
    def __init__(s, t, side, i):
        s.t, s.side, s.name = t, side, f"{t.name}#{i}"
        s.hp = t.HP; s.out = s.dead = False
        s.stunned = s.mstun = False; s.mbonus = 0
        s.shock = 0; s.cur_shock = 0
        s.parries = 0; s.blocked = s.retreated = False
        s.dthresh = 1

    def defend(s, pen):
        t = s.t; opts = []
        dodge = t.dodge if s.hp >= t.HP / 3 else math.ceil(t.dodge / 2)
        r = not s.retreated
        opts.append(('dodge', dodge + (3 if r else 0)))
        if t.parry:
            opts.append(('parry', t.parry - s.parries * (2 if t.fencing else 4)
                         + ((3 if t.fencing else 1) if r else 0)))
        if t.block and not s.blocked:
            opts.append(('block', t.block + (1 if r else 0)))
        kind, val = max(opts, key=lambda o: o[1])
        val -= pen
        if s.stunned or s.mstun:
            val -= 4
        s.retreated = True
        if kind == 'parry': s.parries += 1
        if kind == 'block': s.blocked = True
        return succ(r3d6(), val)

    def take(s, inj):
        t = s.t
        s.hp -= inj; s.shock += inj
        if inj > t.HP / 2 and not succ(r3d6(), t.HT + (3 if t.HPT else 0)):
            s.stunned = True
        while not s.dead and s.hp <= -s.dthresh * t.HP:
            if s.dthresh >= 5 or not succ(r3d6(), t.HT):
                s.dead = True
            s.dthresh += 1
        if s.dead:
            s.out = True

def attack(a, d):
    t = a.t
    eff = t.skill - a.cur_shock - (t.atk_pen if t.attacks > 1 else 0)
    da = max(0, (eff - 14) // 2)
    eff2 = eff - 2 * da
    roll = r3d6()
    if not succ(roll, eff2):
        return
    crit = roll <= 4 or (roll == 5 and eff2 >= 15) or (roll == 6 and eff2 >= 16)
    if not crit and d.defend(da):
        return
    raw = sum(random.randint(1, 6) for _ in range(t.dice)) + t.add
    raw = max(raw, 0 if t.dtype == 'cr' else 1)
    pen = raw - d.t.DR
    if pen <= 0:
        return
    d.take(max(1, int(pen * MULT[t.dtype])))

def fight(side_a, side_b, cap=3, ambush=None, focus=("focus", "random"), max_rounds=3000):
    """side_a/side_b: lists of templates. ambush: None, 'A' (A ambushes B) or 'B'.
    focus: targeting per side, 'focus' (lowest HP) or 'random'."""
    cs = [C(t, 0, i) for i, t in enumerate(side_a)] + [C(t, 1, i) for i, t in enumerate(side_b)]
    surprised = False
    if ambush:
        amb = 0 if ambush == 'A' else 1
        amb_m = min(c.t.stealth - r3d6() for c in cs if c.side == amb)
        def_m = max(c.t.Per - r3d6() for c in cs if c.side != amb)
        if amb_m > def_m:
            surprised = True
            for c in cs:
                if c.side != amb:
                    c.mstun = True
    rnd = 0
    while rnd < max_rounds:
        rnd += 1
        order = sorted([c for c in cs if not c.out], key=lambda c: (-c.t.speed, -c.t.DX, random.random()))
        engaged = {}
        for c in order:
            if c.out:
                continue
            t = c.t
            c.parries = 0; c.blocked = c.retreated = False
            c.cur_shock = 0 if t.HPT else min(4, c.shock); c.shock = 0
            if c.hp <= 0 and not succ(r3d6(), t.HT - int((-c.hp) // t.HP)):
                c.out = True; continue
            if c.mstun:
                if succ(r3d6(), t.IQ + (6 if t.CR else 0) + c.mbonus):
                    c.mstun = False
                c.mbonus += 1
                continue
            if c.stunned:
                if succ(r3d6(), t.HT):
                    c.stunned = False
                continue
            foes = [f for f in cs if f.side != c.side and not f.out]
            if not foes:
                break
            cand = [f for f in foes if len(engaged.get(f.name, ())) < cap or c.name in engaged.get(f.name, ())]
            if not cand:
                continue
            mode = focus[c.side]
            tgt = min(cand, key=lambda f: (f.hp, random.random())) if mode == 'focus' else random.choice(cand)
            engaged.setdefault(tgt.name, set()).add(c.name)
            for _ in range(t.attacks):
                if tgt.out:
                    break
                attack(c, tgt)
        alive = [any(not c.out for c in cs if c.side == s) for s in (0, 1)]
        if not all(alive):
            break
    alive = [any(not c.out for c in cs if c.side == s) for s in (0, 1)]
    winner = 0 if alive[0] and not alive[1] else (1 if alive[1] and not alive[0] else None)
    return dict(winner=winner, rounds=rnd, surprised=surprised,
                deaths=[sum(c.dead for c in cs if c.side == s) for s in (0, 1)],
                down=[sum(c.out for c in cs if c.side == s) for s in (0, 1)])

def run(a, b, n=3000, **kw):
    res = [fight(a, b, **kw) for _ in range(n)]
    return dict(
        win_a=sum(r['winner'] == 0 for r in res) / n,
        rounds=statistics.mean(r['rounds'] for r in res),
        a_death_any=sum(r['deaths'][0] > 0 for r in res) / n,
        a_deaths_mean=statistics.mean(r['deaths'][0] for r in res),
        a_down_mean=statistics.mean(r['down'][0] for r in res),
        surprise_rate=sum(r['surprised'] for r in res) / n,
        timeout=sum(r['winner'] is None for r in res) / n,
    )

# ---------- Ratings ----------
def proxy_rating(t):
    """Illustrative CER-style ADDITIVE rating (NOT the exact Pyramid 3/77 formula):
    OR = (attack skill-10) + avg damage x attacks + (Move-6) + (FP-10)
    PR = (best defense-8) + DR + (HP-10) + (HT-10) + (Will-10) + CR(+1) + HPT(+2)"""
    skill = t.skill - (t.atk_pen if t.attacks > 1 else 0)
    OR = (skill - 10) + (t.dice * 3.5 + t.add) * t.attacks + (t.move - 6) + (t.FP - 10)
    PR = (max(t.parry, t.block, t.dodge) - 8) + t.DR + (t.HP - 10) + (t.HT - 10) + (t.Will - 10) \
         + (1 if t.CR else 0) + (2 if t.HPT else 0)
    return OR + PR

def _dice_dist(n):
    d = {0: 1.0}
    for _ in range(n):
        nd = {}
        for k, p in d.items():
            for f in range(1, 7):
                nd[k + f] = nd.get(k + f, 0) + p / 6
        d = nd
    return d

def exp_injury(a, b):
    """Expected injury per turn a->b, matchup-aware (threshold/DR/defense aware)."""
    eff = a.skill - (a.atk_pen if a.attacks > 1 else 0)
    da = max(0, (eff - 14) // 2); eff2 = eff - 2 * da
    p_hit = p_success(eff2)
    ct = 4 + (1 if eff2 >= 15 else 0) + (1 if eff2 >= 16 else 0)
    p_crit = sum(_dist[3:ct + 1]) / 216
    best_def = max(b.dodge + 3, (b.parry + (3 if b.fencing else 1)) if b.parry else 0,
                   (b.block + 1) if b.block else 0) - da
    p_def = p_success(best_def)
    p_land = p_crit + (p_hit - p_crit) * (1 - p_def)
    e_inj = 0.0
    for s, p in _dice_dist(a.dice).items():
        raw = max(s + a.add, 0 if a.dtype == 'cr' else 1)
        pen = raw - b.DR
        if pen > 0:
            e_inj += p * max(1, int(pen * MULT[a.dtype]))
    return a.attacks * p_land * e_inj

def exchange_pred(a, b):
    """P(a wins) estimate from time-to-kill ratio."""
    ea, eb = exp_injury(a, b), exp_injury(b, a)
    if ea == 0 and eb == 0: return 0.5
    if ea == 0: return 0.0
    if eb == 0: return 1.0
    ttk_a = b.HP / ea; ttk_b = a.HP / eb
    return ttk_b ** 2 / (ttk_a ** 2 + ttk_b ** 2)

# ---------- Sample DF-ish builds (approximate, for testing only) ----------
KNIGHT = T('Knight', 14, 13, 10, 13, 16, 11, 11, 13, 6.5, 5, 18, 2, 1, 'cut',
           parry=15, block=13, dodge=11, DR=6, CR=True, HPT=True, stealth=9)
SWASH = T('Swashbuckler', 11, 15, 11, 12, 11, 11, 12, 12, 7.0, 7, 20, 1, 2, 'imp',
          attacks=2, atk_pen=3, parry=15, dodge=11, fencing=True, DR=2, CR=True, stealth=15)
BARB = T('Barbarian', 17, 12, 10, 13, 22, 10, 12, 14, 6.25, 7, 16, 3, 2, 'cut',
         parry=11, dodge=9, DR=3, HPT=True, stealth=11)
ORC = T('Orc', 12, 11, 9, 11, 13, 10, 10, 11, 5.5, 5, 12, 1, 2, 'cut',
        parry=10, block=9, dodge=9, DR=2, stealth=10)
GOBLIN = T('Goblin', 9, 12, 10, 10, 9, 10, 11, 10, 5.5, 6, 12, 1, 0, 'imp',
           parry=9, dodge=8, DR=1, stealth=13)
OGRE = T('Ogre', 20, 10, 7, 13, 25, 9, 9, 13, 5.75, 6, 12, 3, 3, 'cr',
         parry=9, dodge=8, DR=3, stealth=7)
SPEAR = T('Spearman', 11, 10, 10, 10, 11, 10, 10, 10, 5.0, 5, 12, 1, 1, 'imp',
          parry=11, dodge=10, DR=3, stealth=9)
CANNON = T('GlassCannon', 13, 14, 10, 10, 10, 10, 10, 10, 6.0, 6, 20, 6, 4, 'cut',
           parry=9, dodge=9, DR=0)
TANK = T('Tank', 13, 11, 10, 13, 18, 12, 10, 13, 6.0, 5, 13, 1, 2, 'cut',
         parry=12, block=12, dodge=10, DR=6, CR=True, HPT=True)

BUILDS = [KNIGHT, SWASH, BARB, ORC, GOBLIN, OGRE, SPEAR, CANNON, TANK]
