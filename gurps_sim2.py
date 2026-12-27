"""
GURPS 4e melee simulator, version 2.

Adds to v1 (gurps_sim.py, kept unchanged for reproducibility):
  - Hit locations (B399): penalties, per-location DR, wounding multipliers,
    limb/extremity crippling and injury caps, skull DR +2.
  - Target-location choice by a tactics tier (placeholder until the AR/IN mapping):
        'naive'    torso, no Deceptive Attack
        'basic'    torso, Deceptive Attack down to net 14 (v1 behaviour)
        'targeted' expected-injury-maximising choice of (location, Deceptive level)
  - Critical Hit Table, Critical Head Blow Table, Critical Miss Table,
    Unarmed Critical Miss Table (B556-557), including parry critical failures.
  - Knockdown and stun on major wounds with location modifiers; knockout on
    failure by 5+ or critical failure.  Prone posture, getting up, crippled limbs.
  - Shock per B419, including the 20+ HP rule, doubled shock where the tables say so.
  - Basic Set surprise (B393) consequences: total surprise freezes non-Combat-Reflexes
    characters for 1d turns, then unmodified IQ rolls; Combat Reflexes gives partial
    surprise instead (IQ+6, +1 cumulative per turn).  Detection itself is left to a
    Stealth vs Per Quick Contest because B393 leaves it to the GM.
  - Size and Speed/Range Table (B550) lookup, unit-tested, ready for ranged combat.

v2.1 (house rulings + checked pages B369, B393, B419, B420):
  - Critical failure on ANY active defence counts as a critical hit for the attacker
    (house rule; replaces the Critical Miss Table for parries).
  - Morale: enemies with Cowardice roll vs their self-control number once on the
    first hit they take, and again on first dropping below 1/3 HP; failure = flee.
  - Eyes are unarmoured (house rule, now the confirmed default).
  - B393: partial surprise for Combat Reflexes victims now uses the initiative roll.
  - B420: knockdown also on any head/vitals injury that causes shock; location
    modifiers only for major wounds; Low Pain Threshold -4; dropped weapon on failure.
  - B419: failed -xHP death check by only 1-2 = mortally wounded (out), not dead.

Sources: the B369, B393, B399, B419, B420, B550 and B556-557 pages supplied by the user.  Items taken from
memory rather than supplied pages are marked  [MEMORY]  and should be checked.
Items that are my simplifications are marked  [SIMPLIFIED].

Still not modelled: ranged combat and movement, morale, Feint / All-Out Attack /
Martial Arts maneuvers, dodge and block critical failures (rules not on the pages
supplied).
"""
import random, math, statistics
from dataclasses import dataclass, field, replace
from gurps_sim import T, _dist, p_success, MULT, r3d6

# ---- 2026-11-09 split attributes (bestiary/sim only): Lifting ST (grappling, Basic Lift),
# Striking ST (damage), Athleticism (FP, effort), Fortitude (toughness rolls).  Each falls
# back to the old ST or HT when a template doesn't set it, so old templates behave as before.
def LST(t): v = getattr(t, 'LST', None); return t.ST if v is None else v
def SST(t): v = getattr(t, 'SST', None); return t.ST if v is None else v
def ATH(t): v = getattr(t, 'ATH', None); return t.HT if v is None else v
def FORT(t): v = getattr(t, 'FORT', None); return t.HT if v is None else v

# ============================================================== dice helpers
def succ(roll, eff):
    return roll <= 4 or roll <= min(eff, 16)

def crit_fail(roll, eff):
    """B348: 18 always; 17 if effective skill 15 or less; any roll 10+ over skill."""
    return roll == 18 or (roll == 17 and eff <= 15) or roll >= eff + 10

def crit_success(roll, eff):
    return roll <= 4 or (roll == 5 and eff >= 15) or (roll == 6 and eff >= 16)

CR_MIN = 0          # basic-damage minimum for crushing (Basic Set 0; house rule 2026: 1)

def roll_dice(n, add=0):
    return sum(random.randint(1, 6) for _ in range(n)) + add

_DICE = {}
def dice_dist(n):
    if n not in _DICE:
        d = {0: 1.0}
        for _ in range(n):
            nd = {}
            for k, p in d.items():
                for f in range(1, 7):
                    nd[k + f] = nd.get(k + f, 0) + p / 6
            d = nd
        _DICE[n] = d
    return _DICE[n]

def thrust(ST):
    """Basic thrust damage (B16).  Exact to about ST 40; the Basic Set table
    steps differently above that.  [SIMPLIFIED above ST 40]"""
    if ST <= 10:
        return 1, -6 + (ST - 1) // 2
    n = (ST - 11) // 2
    return 1 + n // 4, [-1, 0, 1, 2][n % 4]

# ============================================================== B550 range table
_LADDER = [2, 3, 5, 7, 10, 15]

def speed_range_mod(yards):
    """Speed/Range modifier (B550).  Round UP to the next table entry."""
    if yards <= 2:
        return 0
    k = 0
    while True:
        for i, base in enumerate(_LADDER):
            if yards <= base * 10 ** k:
                return -(i + 6 * k)
        k += 1

def size_modifier(yards):
    """Size Modifier from longest dimension (B550).  Exact from 2 yd upward; below
    2 yd the Basic Set lists inch/foot values that differ slightly from the
    decimal ladder.  [SIMPLIFIED below 2 yd]"""
    if yards >= 2:
        return -speed_range_mod(yards)
    k = -1
    while True:
        for i, base in enumerate(_LADDER):
            if yards <= base * 10 ** k:
                return i + 6 * k
        k += 1

# ============================================================== hit locations (B399)
PEN = {'torso': 0, 'vitals': -3, 'skull': -7, 'eye': -9, 'face': -5, 'neck': -5,
       'groin': -3, 'arm': -2, 'leg': -2, 'hand': -4, 'foot': -4}
LIMB = {'arm', 'leg'}
EXTREMITY = {'hand', 'foot'}
HEAD = {'skull', 'face', 'eye'}

def allowed_locations(dtype):
    locs = ['torso', 'skull', 'face', 'neck', 'groin', 'arm', 'leg', 'hand', 'foot']
    if dtype in ('imp', 'pi'):          # only impaling / piercing may target vitals and eyes
        locs += ['vitals', 'eye']
    return locs

def wound_mult(loc, dtype):
    base = MULT[dtype]
    if loc in ('skull', 'eye'):
        return 4.0
    if loc == 'vitals':
        return 3.0
    if loc == 'neck':
        return {'cr': 1.5, 'cut': 2.0}.get(dtype, base)
    if loc in LIMB | EXTREMITY:
        return 1.0 if dtype == 'imp' else base   # impaling (and large/huge pi) -> x1
    return base

def injury_cap(loc, HP):
    """Excess limb/extremity damage beyond the crippling minimum is lost."""
    if loc in LIMB:
        return HP // 2 + 1
    if loc in EXTREMITY:
        return HP // 3 + 1
    return None

def cripples(loc, inj, HP):
    return (loc in LIMB and inj > HP / 2) or (loc in EXTREMITY and inj > HP / 3)

# B420: these apply only to a MAJOR wound at that location
KNOCKDOWN_MOD = {'skull': -10, 'eye': -10, 'face': -5, 'vitals': -5,
                 'groin': -5}           # groin: humanoid males only  [SIMPLIFIED: everyone]

# ============================================================== creature template
@dataclass
class T2(T):
    locDR: dict = field(default_factory=dict)   # per-location overrides; default = DR
    eye_DR: int = 0                             # eyes unarmoured (house rule)
    tactics: str = 'targeted'                   # 'naive' | 'basic' | 'targeted'
    natural: bool = False                       # natural weapons -> unarmed crit-miss table
    resistant_weapon: bool = False              # solid crushing / fine / magic
    swinging: bool = True                       # for Critical Miss 14
    CO: int = 10                                # posture-change cost hook (user's CO scale)
    cowardice: int = 0                          # self-control number; 0 = no Cowardice
    LPT: bool = False                           # Low Pain Threshold
    tactics_skill: int = 0                      # Tactics level, for initiative (B393)

def upgrade(t, **kw):
    """Lift a v1 template to v2, keeping every v1 stat."""
    return T2(**{**t.__dict__, **kw})

def dr_at(t, loc):
    if loc == 'eye':
        return t.locDR.get('eye', t.eye_DR)
    base = t.locDR.get(loc, t.DR)
    return base + (2 if loc == 'skull' else 0)

def posture_turns(t):
    """Turns needed to change posture, from the user's corrected CO table."""
    co = getattr(t, 'CO', 10)
    return 3 if co <= 1 else (2 if co == 2 else 1)

# ============================================================== location policy
_POLICY = {}

def best_single_defense(d, da=0, m=1):
    """Defender's defence level against one attack (m>1: mean across a swarm turn)."""
    if m <= 1:
        opts = [d.dodge + 3]
        if d.parry: opts.append(d.parry + (3 if d.fencing else 1))
        if d.block: opts.append(d.block + 1)
        return max(opts) - da
    tot = 0.0; parries = 0; blocked = False; retreated = False
    for _ in range(m):
        opts = [('d', d.dodge + (0 if retreated else 3))]
        if d.parry:
            opts.append(('p', d.parry - parries * (2 if d.fencing else 4)
                         + (0 if retreated else (3 if d.fencing else 1))))
        if d.block and not blocked:
            opts.append(('b', d.block + (0 if retreated else 1)))
        k, v = max(opts, key=lambda o: o[1])
        tot += v; retreated = True
        if k == 'p': parries += 1
        if k == 'b': blocked = True
    return tot / m - da

def expected_injury_at(a, d, loc):
    """Mean injury when a's attack lands on d at loc (no criticals)."""
    dr = dr_at(d, loc); mult = wound_mult(loc, a.dtype); cap = injury_cap(loc, d.HP)
    e = 0.0
    for s, p in dice_dist(a.dice).items():
        raw = max(s + a.add, (CR_MIN if a.dtype == 'cr' else 1))
        pen = raw - dr
        if pen > 0:
            inj = max(1, int(pen * mult))
            if cap: inj = min(inj, cap)
            e += p * inj
    return e

def land_prob(net_skill, defense):
    net_skill = int(net_skill); defense = int(round(defense))
    p_hit = p_success(net_skill)
    ct = 4 + (1 if net_skill >= 15 else 0) + (1 if net_skill >= 16 else 0)
    p_crit = sum(_dist[3:ct + 1]) / 216
    return p_crit + (p_hit - p_crit) * (1 - p_success(defense))

def p_crit_fail(net):
    """Probability that an attack at effective skill `net` critically fails (B348)."""
    net = int(net)
    return sum(_dist[r] for r in range(3, 19)
               if r == 18 or (r == 17 and net <= 15) or r >= net + 10) / 216

def choose_attack(a, d, skill_mod=0, m=1):
    """Pick (location, Deceptive level) for a vs d under a's tactics tier.
    Returns (loc, da, expected injury per attack).

    'targeted' maximises expected injury MINUS the expected cost of a critical miss,
    valued at one turn of the attacker's plain torso attack (most Critical Miss Table
    results cost about a turn).  Without this term the policy happily attacks at
    effective skill 5, where it fumbles twice as often as it hits."""
    key = (id(a), id(d), skill_mod, m)
    if key in _POLICY:
        return _POLICY[key]
    base = a.skill - (a.atk_pen if a.attacks > 1 else 0) + skill_mod
    tier = getattr(a, 'tactics', 'basic')
    if tier == 'naive':
        cands = [('torso', 0)]
    elif tier == 'basic':
        cands = [('torso', max(0, min((base - 14) // 2, (base - 10) // 2)))]
    else:
        cands = [(loc, da) for loc in allowed_locations(a.dtype) for da in range(0, 9)
                 if base + PEN[loc] - 2 * da >= (10 if da else 3)]
        if not cands:
            cands = [('torso', 0)]
    turn_value = land_prob(base, best_single_defense(d, 0, m)) * expected_injury_at(a, d, 'torso')
    best = None
    for loc, da in cands:
        net = base + PEN[loc] - 2 * da
        ev = land_prob(net, best_single_defense(d, da, m)) * expected_injury_at(a, d, loc)
        score = ev - (p_crit_fail(net) * turn_value if tier == 'targeted' else 0)
        if best is None or score > best[3]:
            best = (loc, da, ev, score)
    _POLICY[key] = best[:3]
    return best[:3]

# ============================================================== combatant state
class C:
    def __init__(s, t, side, i):
        s.t, s.side, s.name = t, side, f"{t.name}#{i}"
        s.hp = t.HP; s.out = s.dead = s.fled = False
        s.stunned = s.mstun = False; s.mbonus = 0; s.freeze = 0; s.total_surprise = False
        s.shock = 0; s.shock_cap = 4; s.cur_shock = 0
        s.parries = 0; s.blocked = s.retreated = False
        s.dthresh = 1
        s.prone = bool(getattr(s.t, 'cant_stand', False)); s.getting_up = 0   # a calf too new to stand fights lying
        s.lose_turns = 0                 # Ready / recovery turns owed
        s.def_pen_until_turn = 0         # temporary defence penalty (lose balance etc.)
        s.atk_pen_next = 0               # one-turn attack penalty, applies next turn
        s.atk_pen_now = 0
        s.exposed_to = None              # foe who is behind us until our next turn
        s.weapon_arm = False; s.shield_arm = False; s.leg = False
        s.funny_bone = 0                 # temporary weapon-arm cripple, turns left
        s.atk_mod = 0; s.dmg_mod = 0     # persistent penalties (broken weapon, torn muscle...)
        s.morale_hit_done = False; s.morale_third_done = False

    # ---- effective numbers -----------------------------------------------------
    def attack_skill_mod(s):
        m = -s.cur_shock - s.atk_mod - s.atk_pen_now
        if s.prone: m -= 4
        if (s.weapon_arm or s.funny_bone > 0) and not s.t.natural: m -= 4   # off-hand
        return m

    def defend(s, da, attacker):
        t = s.t
        if s.exposed_to == attacker.name:
            return False                                     # attacked from behind
        dodge = t.dodge if s.hp >= t.HP / 3 else math.ceil(t.dodge / 2)
        can_retreat = not (s.retreated or s.stunned or s.mstun or s.prone)
        opts = [('dodge', dodge + (3 if can_retreat else 0))]
        parry_ok = t.parry and not ((s.weapon_arm or s.funny_bone > 0) and not t.natural)
        if parry_ok:
            opts.append(('parry', t.parry - s.parries * (2 if t.fencing else 4)
                         + ((3 if t.fencing else 1) if can_retreat else 0)))
        if t.block and not s.blocked and not s.shield_arm:
            opts.append(('block', t.block + (1 if can_retreat else 0)))
        kind, val = max(opts, key=lambda o: o[1])
        val -= da + s.def_pen_until_turn
        if s.stunned or s.mstun: val -= 4
        if s.prone: val -= 3
        if not s.retreated: s.retreated = True
        if kind == 'parry': s.parries += 1
        if kind == 'block': s.blocked = True
        roll = r3d6()
        if crit_fail(roll, val):
            return 'crit'               # house rule: defence crit fail = attacker crits
        return succ(roll, val)

    # ---- injury ----------------------------------------------------------------
    def add_shock(s, inj, double=False):
        t = s.t
        per = t.HP // 10 if t.HP >= 20 else 1              # B419: -1 per HP/10 if 20+ HP
        pts = inj // per if per > 1 else inj
        if double:
            pts *= 2; s.shock_cap = max(s.shock_cap, 8)
        s.shock += pts

    def knockdown_roll(s, loc, major):
        """B420.  Location modifiers apply only to a major wound there."""
        t = s.t
        eff = FORT(t) + (3 if t.HPT else 0) - (4 if t.LPT else 0)
        if major:
            eff += KNOCKDOWN_MOD.get(loc, 0)
        roll = r3d6()
        if succ(roll, eff):
            return
        if crit_fail(roll, eff) or roll - eff >= 5:
            s.out = True                                    # knocked unconscious
            return
        s.stunned = True; s.prone = True
        if not t.natural:
            s.lose_turns = max(s.lose_turns, 1)             # dropped what he held

    def morale(s, trigger):
        """House rule: enemies with Cowardice roll vs self-control on the first hit
        and again on first dropping below 1/3 HP.  Failure: they flee."""
        if not s.t.cowardice or s.side != 1 or s.out:
            return
        if trigger == 'hit':
            if s.morale_hit_done: return
            s.morale_hit_done = True
        else:
            if s.morale_third_done: return
            s.morale_third_done = True
        if r3d6() > s.t.cowardice:
            s.out = True; s.fled = True                     # [SIMPLIFIED] leaves at once

    def take(s, inj, loc, major=False, double_shock=False):
        t = s.t
        s.hp -= inj
        if not t.HPT:
            s.add_shock(inj, double=double_shock)
        is_major = major or inj > t.HP / 2 or cripples(loc, inj, t.HP)
        if cripples(loc, inj, t.HP) or (major and (loc in LIMB | EXTREMITY)):
            s.cripple(loc)
        per = t.HP // 10 if t.HP >= 20 else 1
        shock_causing = (not t.HPT) and inj >= per
        if not s.out and (is_major or (loc in HEAD | {'vitals'} and shock_causing)):
            s.knockdown_roll(loc, is_major)
        while not s.dead and s.hp <= -s.dthresh * t.HP:
            if s.dthresh >= 5:
                s.dead = True                               # -5xHP: dead outright
            else:
                r = r3d6()
                if not succ(r, FORT(t)):
                    if r - FORT(t) <= 2:
                        s.out = True                        # mortally wounded, not dead
                    else:
                        s.dead = True
            s.dthresh += 1
        if s.dead:
            s.out = True
        if not s.out and s.hp < t.HP / 3:
            s.morale('third')

    def cripple(s, loc, temporary=0):
        if loc in ('arm', 'hand'):
            if random.random() < 0.5:
                if temporary:
                    s.funny_bone = max(s.funny_bone, temporary)
                else:
                    s.weapon_arm = True
            elif s.t.block:
                s.shield_arm = True
        elif loc in ('leg', 'foot') and not temporary:
            s.leg = True; s.prone = True                    # [SIMPLIFIED] no hopping

# ============================================================== critical hits
def resolve_hit(a, d, loc, crit):
    """Damage resolution including the Critical Hit / Critical Head Blow tables."""
    t = a.t
    dice, add = t.dice, t.add - a.dmg_mod
    mode = None                        # 'x2','x3','max'
    dr = dr_at(d.t, loc)
    major = False; double_shock = False; drop = False; off_balance = False
    if crit:
        r = r3d6()
        if loc in HEAD:
            if r == 3:   mode = 'max'; dr = 0
            elif r in (4, 5):
                dr = math.ceil(dr / 2); major = True
            elif r in (6, 7):
                if loc in ('face', 'skull'):
                    loc = 'eye'; dr = dr_at(d.t, 'eye')     # face/skull -> treated as eye
                # already an eye hit: normal head-blow damage
            elif r == 8:  off_balance = True
            elif r == 14: drop = True
            elif r == 15: mode = 'max'
            elif r == 16: mode = 'x2'
            elif r == 17: dr = math.ceil(dr / 2)
            elif r == 18: mode = 'x3'
        else:
            if r in (3, 18): mode = 'x3'
            elif r in (4, 17): dr = dr // 2
            elif r in (5, 16): mode = 'x2'
            elif r in (6, 15): mode = 'max'
            elif r in (7, 13, 14): major = True
            elif r == 8:  double_shock = True
            elif r == 12: drop = True
    if mode == 'max':
        raw = dice * 6 + add
    else:
        raw = roll_dice(dice, add)
        if mode == 'x2': raw *= 2
        if mode == 'x3': raw *= 3
    raw = max(raw, (CR_MIN if t.dtype == 'cr' else 1))
    if drop:
        d.lose_turns = max(d.lose_turns, 1)                 # must Ready the item again
    if off_balance:
        d.lose_turns = max(d.lose_turns, 1)                 # Do Nothing, defends normally
    pen = raw - dr
    if pen <= 0:
        return
    inj = max(1, int(pen * wound_mult(loc, t.dtype)))
    cap = injury_cap(loc, d.t.HP)
    if cap:
        inj = min(inj, cap)
    groin_dbl = loc == 'groin' and t.dtype == 'cr'     # applied to all  [SIMPLIFIED]
    if double_shock and loc in LIMB | EXTREMITY and not cripples(loc, inj, d.t.HP):
        d.cripple(loc, temporary=max(2, 16 - FORT(d.t)))       # "funny-bone" cripple
    d.take(inj, loc, major=major, double_shock=double_shock or groin_dbl)
    if not d.out:
        d.morale('hit')            # house rule (rev. 2026-11-05): first hit that injures

# ============================================================== critical misses
def crit_miss(c, parrying=False):
    t = c.t
    r = r3d6()
    if t.natural:                                           # Unarmed Critical Miss Table
        if r in (3, 18):
            c.out = True                                    # knocks itself out
        elif r in (4, 17):
            if r == 17 and 3 <= t.IQ <= 5:
                c.out = True; c.fled = True                 # animal loses its nerve
                return
            c.hp -= 1; c.atk_mod += 2                       # strained limb / pulled muscle
        elif r in (5, 6, 16):
            nd, na = thrust(SST(t))
            dmg = max(0, roll_dice(nd, na) - dr_at(t, 'arm'))
            if r == 6:
                dmg //= 2; c.dmg_mod += 1                   # natural weapon breaks: -1 dmg
            if dmg > 0:
                c.take(min(dmg, injury_cap('arm', t.HP)), 'arm')
        elif r in (7, 14):
            if parrying: c.prone = True
            else: c.exposed_to = '__any__'                  # stumbled past; back exposed
        elif r == 8:
            c.prone = True
        elif r in (9, 10, 11, 13):
            c.def_pen_until_turn = 2
        elif r == 12:
            if not succ(r3d6(), t.DX): c.prone = True
        elif r == 15:
            c.hp -= max(0, roll_dice(1, -3))
            c.atk_pen_next = 1; c.def_pen_until_turn = 1
            c.atk_mod += 1 if t.HPT else 3                  # torn muscle
        return
    # ---- armed: Critical Miss Table
    if r in (3, 4, 17, 18):
        if t.resistant_weapon:
            r2 = r3d6()
            if r2 not in (3, 4, 17, 18):
                c.lose_turns = max(c.lose_turns, 1)         # merely dropped
                return
        c.atk_mod += 2; c.dmg_mod += 1                      # backup weapon  [SIMPLIFIED]
        c.lose_turns = max(c.lose_turns, 1)
    elif r in (5, 6):
        r_eff = r
        if t.dtype in ('imp', 'pi') and not parrying:
            r2 = r3d6()
            if r2 not in (5, 6):
                return crit_miss_armed_other(c, r2, parrying)
            r_eff = r2
        loc = 'arm' if random.random() < 0.5 else 'leg'
        raw = max(roll_dice(t.dice, t.add), (CR_MIN if t.dtype == 'cr' else 1))
        if r_eff == 6: raw //= 2
        pen = raw - dr_at(t, loc)
        if pen > 0:
            inj = min(max(1, int(pen * wound_mult(loc, t.dtype))), injury_cap(loc, t.HP))
            c.take(inj, loc)
    else:
        crit_miss_armed_other(c, r, parrying)

def crit_miss_armed_other(c, r, parrying):
    t = c.t
    if r in (7, 13):
        c.def_pen_until_turn = 2                            # lose balance
    elif r in (8, 12):
        c.lose_turns = max(c.lose_turns, 1)                 # weapon turns in hand
    elif r in (9, 10, 11):
        c.lose_turns = max(c.lose_turns, 1)                 # drop weapon
    elif r == 14:
        if t.swinging and not parrying:
            c.lose_turns = max(c.lose_turns, 2)             # flies 1d yards  [SIMPLIFIED]
        else:
            c.lose_turns = max(c.lose_turns, 1)
    elif r == 15:
        c.weapon_arm = True                                 # strained shoulder, 30 min
    elif r == 16:
        c.prone = True                                      # fall down
    elif r in (3, 4, 17, 18):
        c.atk_mod += 2; c.dmg_mod += 1; c.lose_turns = max(c.lose_turns, 1)

# ============================================================== attack
def attack(a, d):
    t = a.t
    mod = a.attack_skill_mod()
    loc, da, _ = choose_attack(t, d.t, skill_mod=mod)
    base = t.skill - (t.atk_pen if t.attacks > 1 else 0) + mod
    net = base + PEN[loc] - 2 * da
    roll = r3d6()
    if crit_fail(roll, net):
        crit_miss(a)
        return
    if not succ(roll, net):
        return
    crit = crit_success(roll, net)
    if not crit:
        res = d.defend(da, a)
        if res == 'crit':
            crit = True
        elif res:
            return
    resolve_hit(a, d, loc, crit)

# ============================================================== surprise (B393)
def initiative(side):
    """B393 initiative roll for one side.  Leader = highest-IQ member  [ASSUMPTION]."""
    members = [c.t for c in side]
    leader = max(members, key=lambda t: t.IQ)
    mod = 2 if leader.CR else (1 if any(t.CR for t in members) else 0)
    ts = getattr(leader, 'tactics_skill', 0)
    mod += 2 if ts >= 20 else (1 if ts >= 1 else 0)
    return random.randint(1, 6) + mod, leader.IQ

def apply_surprise(cs, amb):
    """B393.  Victims without Combat Reflexes are totally surprised: they freeze for
    1d seconds, then roll basic IQ at the start of each turn (no cumulative bonus);
    on a success they Do Nothing that turn and act normally after.  Victims WITH
    Combat Reflexes never freeze and are only partially surprised: the two sides roll
    initiative; if the victims' side wins or ties, those characters are not surprised.
    Otherwise they are mentally stunned and roll IQ+6, +1 cumulative from turn 2."""
    victims = [c for c in cs if c.side != amb]
    ambushers = [c for c in cs if c.side == amb]
    cr_victims = [c for c in victims if c.t.CR]
    cr_stunned = False
    if cr_victims:
        ra, iq_a = initiative(ambushers)
        rv, iq_v = initiative(victims)
        if iq_a > iq_v: ra += 1
        elif iq_v > iq_a: rv += 1
        cr_stunned = ra > rv
    any_surprised = False
    for c in victims:
        if c.t.CR:
            if cr_stunned:
                c.mstun = True; c.total_surprise = False; any_surprised = True
        else:
            c.mstun = True; c.total_surprise = True; any_surprised = True
            c.freeze = random.randint(1, 6)
    return any_surprised

# ============================================================== fight loop
def fight(side_a, side_b, cap=3, ambush=None, focus=("focus", "random"), max_rounds=3000):
    cs = [C(t, 0, i) for i, t in enumerate(side_a)] + [C(t, 1, i) for i, t in enumerate(side_b)]
    surprised = False
    if ambush:
        amb = 0 if ambush == 'A' else 1
        amb_m = min(c.t.stealth - r3d6() for c in cs if c.side == amb)
        def_m = max(c.t.Per - r3d6() for c in cs if c.side != amb)
        if amb_m > def_m:
            surprised = apply_surprise(cs, amb)
    rnd = 0
    while rnd < max_rounds:
        rnd += 1
        order = sorted([c for c in cs if not c.out],
                       key=lambda c: (-c.t.speed, -c.t.DX, random.random()))
        engaged = {}
        for c in order:
            if c.out:
                continue
            t = c.t
            # start-of-turn bookkeeping
            c.parries = 0; c.blocked = c.retreated = False
            c.cur_shock = 0 if t.HPT else min(c.shock_cap, c.shock)
            c.shock = 0; c.shock_cap = 4
            c.def_pen_until_turn = 0; c.exposed_to = None
            c.atk_pen_now = c.atk_pen_next; c.atk_pen_next = 0
            if c.funny_bone > 0: c.funny_bone -= 1
            if c.hp <= 0 and not succ(r3d6(), FORT(t) - int((-c.hp) // t.HP)):
                c.out = True; continue
            if c.mstun:
                if c.freeze > 0:
                    c.freeze -= 1; continue
                bonus = (6 + c.mbonus) if not c.total_surprise else 0
                if succ(r3d6(), t.IQ + bonus):
                    c.mstun = False
                c.mbonus += 1
                continue
            if c.stunned:
                if succ(r3d6(), FORT(t)):
                    c.stunned = False
                continue
            if c.lose_turns > 0:
                c.lose_turns -= 1; continue
            if c.prone and not c.leg:
                c.getting_up += 1
                if c.getting_up >= posture_turns(t):
                    c.prone = False; c.getting_up = 0
                continue
            foes = [f for f in cs if f.side != c.side and not f.out]
            if not foes:
                break
            cand = [f for f in foes
                    if len(engaged.get(f.name, ())) < cap or c.name in engaged.get(f.name, ())]
            if not cand:
                continue
            tgt = (min(cand, key=lambda f: (f.hp, random.random()))
                   if focus[c.side] == 'focus' else random.choice(cand))
            engaged.setdefault(tgt.name, set()).add(c.name)
            for _ in range(t.attacks):
                if tgt.out or c.out:
                    break
                attack(c, tgt)
            if c.exposed_to == '__any__':
                c.exposed_to = tgt.name
        alive = [any(not c.out for c in cs if c.side == s) for s in (0, 1)]
        if not all(alive):
            break
    alive = [any(not c.out for c in cs if c.side == s) for s in (0, 1)]
    winner = 0 if alive[0] and not alive[1] else (1 if alive[1] and not alive[0] else None)
    return dict(winner=winner, rounds=rnd, surprised=surprised,
                deaths=[sum(c.dead for c in cs if c.side == s) for s in (0, 1)],
                down=[sum(c.out for c in cs if c.side == s) for s in (0, 1)],
                fled=[sum(c.fled for c in cs if c.side == s) for s in (0, 1)])

def run(a, b, n=3000, **kw):
    res = [fight(a, b, **kw) for _ in range(n)]
    return dict(
        win_a=sum(r['winner'] == 0 for r in res) / n,
        rounds=statistics.mean(r['rounds'] for r in res),
        a_death_any=sum(r['deaths'][0] > 0 for r in res) / n,
        a_down_mean=statistics.mean(r['down'][0] for r in res),
        surprise_rate=sum(r['surprised'] for r in res) / n,
        timeout=sum(r['winner'] is None for r in res) / n,
        fled_b=statistics.mean(r['fled'][1] for r in res),
    )

# ============================================================== v2 builds
from gurps_sim import KNIGHT, SWASH, BARB, ORC, GOBLIN, OGRE, SPEAR, CANNON, TANK
KNIGHT2 = upgrade(KNIGHT, tactics='targeted', resistant_weapon=False)
SWASH2 = upgrade(SWASH, tactics='targeted', swinging=False)
BARB2 = upgrade(BARB, tactics='targeted')
ORC2 = upgrade(ORC, tactics='basic')
GOBLIN2 = upgrade(GOBLIN, tactics='basic', swinging=False)
OGRE2 = upgrade(OGRE, tactics='naive', resistant_weapon=True)     # solid club
SPEAR2 = upgrade(SPEAR, tactics='basic', swinging=False)
CANNON2 = upgrade(CANNON, tactics='targeted')
TANK2 = upgrade(TANK, tactics='basic')
BUILDS2 = [KNIGHT2, SWASH2, BARB2, ORC2, GOBLIN2, OGRE2, SPEAR2, CANNON2, TANK2]
