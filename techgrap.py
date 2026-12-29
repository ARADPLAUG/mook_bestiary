"""Technical Grappling (Martial Arts: Technical Grappling; GM, 2026-12-29).  Replaces the Basic Set grapple:
no flat -4 DX, no takedown/pin/Quick Contest to break free.

  Control Points (TG5): a grappling attack that hits rolls thrust for Trained ST as CP (0 still grips).
    The CP kept can't exceed Trained ST (TG6).  The Cripple has no grappling skill, so no training bonus.
  Active control (TG5, 9), on the held part: -1 ST per full 2 CP; -1 DX per ST/5 CP (rounded normally), or for
    ST 5 or less -5/ST DX per CP (rounded normally, so ST 1: -5, ST 2-3: -2, ST 4-5: -1 per CP).  Half
    the CP elsewhere (referred control); torso + head together for whole-body actions and Dodge, which
    loses a quarter of the DX penalty (rounded up) (TG6, 22).  It lowers the target's skill, ST and damage.
  Size (TG9): each point of SM gives the larger fighter +1 DX (already in sizemelee) and +15% Trained ST.
  Bare skin (TG7): the Cripple is naked, so 1 comes off every CP roll, his and the animal's; a total under 0
    comes off the grip.  Not against an animal with a significant pelt (PELT).
  Break Free (TG35) is an attack on the grip at DX; the holder may dodge; CP rolled come off the grip, and
    below 0 it's gone.
  Finishing (TG34, 36): spend CP to cap the injury, then a Quick Contest of ST against the higher of its ST
    and HT.  Choke or Strangle (needs the neck; x1.5, and it starts to suffocate: 1 FP a second while the
    neck is held, B436) or Bear Hug (needs the torso; injury only on a smaller foe; weight penalty, TG8).
    Or he kicks or tramples what he holds.
  Extra effort (TG6): Mighty Blows gives a grappling attack +2 CP, or a Contest +2, even on an All-Out Attack.
He picks where to grab: torso (0) or neck (-3, TG7).  He fights by a plan (PLAN), the one that serves him best
against that animal; autotune tries them all.
  Force Posture Change (TG37), in the "_down" plans: a Quick Contest, his ST or DX against its, at -4 for
    standing to lying and +1 because he drops to his knees with it to keep the hold.  CP can be spent on it.
    Kneeling he's at -2 to grapple and defend, and can only punch or squeeze.
  All-Out (TG20-21): an animal that attacks All-Out has no active defence and no ST or DX roll in a Contest;
    it keeps its HT roll, ST to resist injury, and ST-4 where its ST stands for its mass (Force Posture Change).  Committed: -2.
  Shell-Bound: once held, a tortoise he can lift is turned over by the GM's four-second lift (shell.py).
Not modelled: Change Position (getting behind it), Wrench Limb and Neck Snap (ST-4: hopeless at ST 6), Grab and
Smash, reversals by animals (no hands), animals that grapple, the optional Weight and Grappling table (except
where Bear Hug always uses it), Harsh Realism's scaled Trained ST (he has no training), the grip lost by freeing
a hand to punch.
"""
import math, random
import gurps_sim2 as G, gurps_sim3 as S, gurps_grap as GG, roster_final as F
from gurps_sim3 import C3, p_success, crit_fail, crit_success, succ, r3d6
import fp_rule, sizemelee, finish, footing
from finish import _margin_dist

ENABLED = True
BARE_SKIN = 1                             # Control Resistance on both sides: he's naked (TG7; sweaty would be 2)
PELT = {'Cape hare', 'Arabian bustard (hen)', 'Arabian bustard (male)'}   # thick fur or feathers: something to hold,
def cr(c, T):                             # so it doesn't count (GM, 2026-12-30); short hair and scales do count
    return 0 if any(getattr(x.t, 'name', '') in PELT or F.R.get(x.t.name, {}).get('pelt') for x in (c, T)) else BARE_SKIN
PLANS = ('strike', 'opening', 'torso', 'torso_eager', 'torso_down', 'neck', 'neck_eager', 'neck_down')
SPEND = 0.2                               # what a CP kept is worth to him, in HP of injury, when he chooses how many to spend
PLAN = {}                                 # PLAN['*'] overrides the roster's "plan" (his best against that animal)
WEIGHTS = {'Addax calf (just born)': 11, 'Addax calf (hours old)': 11, 'Addax calf (newborn)': 13,      # lb, typical
           'Addax calf (weeks old)': 25, 'Addax calf (months old)': 70, 'Addax (yearling)': 130, 'Addax cow': 180,
           'Addax bull': 230, 'Dorcas gazelle fawn (newborn)': 3, 'Dorcas gazelle fawn (weeks old)': 6,
           'Dorcas gazelle doe': 30, 'Dorcas gazelle buck': 37, 'Arabian bustard (hen)': 10,
           'Arabian bustard (male)': 17, 'Cape hare': 4, 'Diadem snake': 1, 'Egyptian spiny-tailed lizard': 4}
VIA = {'Dorcas gazelle fawn (newborn)': 'limb', 'Dorcas gazelle fawn (weeks old)': 'limb', 'Cape hare': 'limb',
       'Egyptian spiny-tailed lizard': 'limb'}               # kicks, claws, tail: not the head
WEIGHT = lambda t: F.R.get(t.name, {}).get('weight') or WEIGHTS.get(t.name, 0)
CT = {'grab': 0, 'broke': 0, 'choke': 0, 'hug': 0, 'held_strike': 0, 'suff': 0, 'down': 0}

rn = lambda x: math.floor(x + 0.5)
def sm_diff(a, b): return getattr(a, 'SM', 0) - getattr(b, 'SM', 0)
def tr_st(c, other):
    """current Trained ST: Lifting ST, less active control on it, +15% per SM he's larger."""
    st = GG.LST(c.t) - (st_pen(c, 'body') if held(c) else 0)
    return max(0, rn(st * (1 + 0.15 * max(0, sm_diff(c.t, other.t)))))
def held(s): return bool(GG.grapplers(s)) and getattr(s, 'cp', None) is not None
def dx_loss(eff, st):
    if st <= 5: return eff * math.ceil(5 / max(1, st) - 0.5)
    return eff // rn(st / 5)
def pen(s, part): return dx_loss(eff_cp(s, part), GG.LST(s.t))          # DX penalty of active control
def st_pen(s, part): return eff_cp(s, part) // 2                         # and the ST penalty
def eff_cp(s, part):
    """the CP that count for an action with this part of the body."""
    cp = s.cp; loc = s.cp_loc
    if part == 'whole': eff = cp + cp // 2             # torso + head: the held one and half on the other
    elif part == 'body': eff = cp if loc == 'torso' else cp // 2
    elif part == 'head': eff = cp if loc == 'neck' else cp // 2
    else: eff = cp // 2
    return eff
def strike_part(t): return VIA.get(t.name, 'head')
def thr(st):
    return G.thrust(max(1, st)) if st >= 1 else None
def roll_cp(st, add=0, cr=0):
    d = thr(st)
    return 0 if d is None else max(0, G.roll_dice(d[0], d[1] + add)) - cr
def e_cp(st, add=0, cr=0):
    d = thr(st)
    if d is None: return 0.0
    return sum(p * (max(0, s + d[1] + add) - cr) for s, p in G.dice_dist(d[0]).items())
def p_over(st, cp, add=0, cr=0):
    d = thr(st)
    if d is None: return 0.0
    return sum(p for s, p in G.dice_dist(d[0]).items() if max(0, s + d[1] + add) - cr > cp)

def drop(T):
    GG.release(T); T.cp = None; T.suff = False

# ------------------------------------------------------------------ state, skill, defence, damage
_init = C3.__init__
def __init__(s, t, side, i):
    _init(s, t, side, i); s.cp = None; s.cp_loc = 'torso'; s.suff = False; s.kneel = False
C3.__init__ = __init__

_bs = C3.base_skill
def base_skill(s, tgt=None):
    b = _bs(s, tgt)
    if ENABLED and held(s): b += 4 - pen(s, strike_part(s.t))        # active control replaces the -4
    return b
C3.base_skill = base_skill

_dv = C3.defense_value
def defense_value(s, attacker, profile=None, telegraphic=False, mutate=False):
    kind, val = _dv(s, attacker, profile, telegraphic, mutate)
    if ENABLED and kind == 'dodge' and held(s):
        val += 1 - math.ceil(pen(s, 'whole') / 4)
    if ENABLED and kind is not None and getattr(s, 'kneel', False): val -= 2
    return kind, val
C3.defense_value = defense_value

def defend(T, c, tel):
    """an active defence against a grappling attack; True if it works."""
    kind, val = T.defense_value(c, telegraphic=tel, mutate=True)
    if kind is None: return False
    val += GG.FEVERISH(T)
    return val >= 3 and succ(r3d6(), val)

# ------------------------------------------------------------------ his grappling attacks
MAN = {'committed': (2, 0, 'committed', 0.97), 'aoa_det': (4, 0, 'aoa', 0.92), 'aoa_str': (0, 2, 'aoa', 0.92)}
def best_grapple(c, T, loc_pen=0):
    base = GG.grab_skill(c, T) - 2 + loc_pen - (2 if c.kneel else 0)
    st = tr_st(c, T); best = None
    for m, (hit, add, prof, w) in MAN.items():
        for tel in (False, True):
            sk = base + hit + (4 if tel else 0)
            if sk < 3: continue
            k, d = T.defense_value(c, telegraphic=tel)
            pl = p_success(sk) * (1 - (p_success(d) if k is not None and d >= 3 else 0))
            v = w * pl * (1 + e_cp(st, add + 2, cr(c, T)))
            if best is None or v > best[0]: best = (v, m, tel, sk, add, prof)
    return best

def grapple(c, T, m, loc, new):
    _, _, tel, sk, add, _ = m
    roll = r3d6()
    if crit_fail(roll, sk): G.crit_miss(c); return
    if not succ(roll, sk): return
    if not crit_success(roll, sk - (4 if tel else 0)) and defend(T, c, tel): return
    if fp_rule.fp_left_ok(c): c.fp -= 1; add += 2             # Mighty Blows: All-Out (Strong)
    st = tr_st(c, T); cp = roll_cp(st, add, cr(c, T))
    if new:
        if cp < 0: return
        T.grappled_by.add(c); c.grappling = T; T.cp = 0; T.cp_loc = loc; T.suff = False; T.lift = 0; CT['grab'] += 1
    T.cp += cp
    if T.cp < 0: drop(T); return
    T.cp = min(T.cp, max(st, 1))

ENC = ((0, 9), (1, 8), (2, 7), (3, 6), (3.5, 5), (4, 4), (4.2, 3), (4.5, 2), (5, 1), (6, 0), (7, -1), (7.5, -2),
       (7.8, -3), (8, -4), (8.5, -5), (9, -6), (10, -7), (11, -8), (12, -9), (13, -10), (14.5, -11), (16, -12))
def hug_pen(c, T):
    x = WEIGHT(T.t) / (GG.LST(c.t) ** 2 / 5) + 3
    return min(0, next((m for lim, m in ENC if x <= lim), -20))
def squeeze_opts(c, T):
    """(kind, his number) for the Contests open to him now, before +2 All-Out (Contest) and +2 Mighty."""
    st = tr_st(c, T); d = sm_diff(c.t, T.t)
    if T.cp_loc == 'neck': return [('choke', st)]
    return [('hug', st + hug_pen(c, T))] if d >= 1 else []
def its_number(T):
    """what it resists a choke or bear hug with: ST or HT, even after an All-Out Attack (it's resisting injury, TG20)."""
    return max(GG.LST(T.t) - st_pen(T, 'whole') - (2 if T.maneuver == 'committed' else 0), S.FORT(T.t))
def down_numbers(c, T):
    d = sm_diff(c.t, T.t); p = pen(T, 'whole'); q = st_pen(T, 'whole')
    a = max(tr_st(c, T), c.t.CO + c.attack_skill_mod() + (footing.ATK if footing.bad(c) else 0) + max(0, d)) + 2 - 3   # GM: footing doesn't count
    if T.maneuver == 'aoa': b = GG.LST(T.t) - q - 4
    else: b = max(tr_st(T, c) if not held(T) else rn((GG.LST(T.t) - q) * (1 + .15 * max(0, -d))),
                  T.t.CO + max(0, -d) - p) - (2 if T.maneuver == 'committed' else 0)
    return a, b
_SQ = {}
def squeeze_ev(kind, a, b, cp, dr):
    key = (kind, a, b, cp, dr)
    if key not in _SQ:
        dist = _margin_dist(a, b) if a >= 3 else {}; best = (0.0, 0)
        for s in range(1, cp + 1):
            ev = sum(p * inj(kind, min(s, m), dr) for m, p in dist.items()) - SPEND * s
            if ev > best[0]: best = (ev, s)
        _SQ[key] = best
    return _SQ[key]
def inj(kind, x, dr):
    x = max(0, x - dr)
    return int(x * 1.5) if kind == 'choke' else x

def threat(T, c):
    """best effective skill of anything it can do to him with an All-Out Attack."""
    return max(T.base_skill(c) + 4, break_skill(T, c) + 4)
def break_skill(T, holder):
    foot = T.attack_skill_mod()
    return T.t.CO + foot - pen(T, 'body') + max(0, sm_diff(T.t, holder.t))

def pc_turn(c, T, threats, plan):
    loc = 'neck' if plan.startswith('neck') else 'torso'
    if c.grappling is None or c.grappling is not T or T.cp is None:
        m = best_grapple(c, T, -3 if loc == 'neck' else 0)
        if m is None: return None
        return ('tg_grab', T, m, loc), m[5]
    if T.suff:                                              # a crushed windpipe, still held
        T.fp -= 1; CT['suff'] += 1
        if T.fp <= 0 and not succ(r3d6(), T.t.Will):
            T.out = True; return ('noop', c), 'attack'
    if F.R.get(T.t.name, {}).get('shell_bound') and 0 < WEIGHT(T.t) <= 8 * GG.LST(c.t) ** 2 / 5:
        return ('takedown', T), 'attack'
    if plan.endswith('down') and T.cp >= 1 and not T.prone:
        a, b = down_numbers(c, T); a += 2 if fp_rule.fp_left_ok(c) else 0
        s = max(range(T.cp + 1), key=lambda s: GG.p_qc(a, b - s) * (1 + 0.1 * (T.cp - s)))
        if GG.p_qc(a, b - s) > 0.1: return ('tg_down', T, a, b, s), 'aoa'
    cap = max(1, tr_st(c, T)); eager = plan.endswith('eager')
    m = best_grapple(c, T)
    controlled = T.cp >= cap or threat(T, c) < 3
    if m is not None and not (controlled or (eager and T.cp >= 1)):
        return ('tg_more', T, m), m[5]
    # finish it: squeeze, or kick or trample it while he holds it
    best = (0.0, None, 'aoa')
    hp = T.hp_eff()
    for mode in (('punch',) if c.kneel else ('punch', 'kick', 'trample')):
        if getattr(c, 't_' + mode) is None or (mode == 'trample' and not GG.can_trample(c, T)): continue
        GG._with_mode(c, mode)
        try: tb = S.options_ev(c, T, threats)
        finally: GG._with_mode(c, 'punch')
        for k, v in tb.items():
            if v[1] > best[0]: best = (v[1], ('strike', mode, k), v[2])
    ee = 2 if fp_rule.fp_left_ok(c) else 0
    for kind, a in squeeze_opts(c, T):
        ev, s = squeeze_ev(kind, a + 2 + ee, its_number(T), T.cp, G.dr_at(T.t, 'neck' if kind == 'choke' else 'torso'))
        if kind == 'choke' and not T.suff: ev *= 1.5                                # it also cuts off its air
        if s and ev > best[0]: best = (ev, ('tg_squeeze', T, kind, a + 2 + ee, s, ee), 'aoa')
    if best[1] is None:
        return (('tg_more', T, m), m[5]) if m is not None else (('noop', c), 'attack')
    return best[1], best[2]

def animal_turn(c, holder):
    """held: break the grip if the chance is fair (30%, or it panics), else All-Out at the holder (GM, 2026-12-28)."""
    aoa = 4 if c.t.IN >= 2 else 0; prof = 'aoa' if aoa else 'attack'
    bk = break_skill(c, holder) + aoa; st = max(0, tr_st(c, holder))
    k, d = holder.defense_value(c)
    p = (p_success(bk) if bk >= 3 else 0) * (1 - (p_success(d) if k is not None and d >= 3 else 0)) * p_over(st, c.cp, 0, cr(c, holder))
    can_hit = c.base_skill(holder) + aoa >= 3
    if bk >= 3 and st >= 1 and (c.wants_flee or p >= 0.3 or not can_hit): return ('tg_break', holder, bk), prof
    if can_hit and not c.wants_flee: return ('tg_bite', holder, aoa), prof
    return ('noop', c), 'attack'

_choose = S.choose_maneuver
def choose(c, tgt, threats):
    if not ENABLED: return _choose(c, tgt, threats)
    if getattr(c.t, 'human', False):
        T = c.grappling or tgt
        if c.kneel and c.grappling is None:
            c.kneel = False; return ('noop', c), 'attack'                      # he gets back on his feet
        if not getattr(T, 'flipped', False) and not getattr(T.t, 'spines', None):
            plan = PLAN.get('*') or F.R.get(T.t.name, {}).get('plan', 'strike')
            if plan == 'opening':                    # strikes, and goes for the neck once it's stunned or down
                plan = 'neck_eager' if (c.grappling is not None or T.stunned or T.mstun or T.prone) else 'strike'
            if plan != 'strike':
                r = pc_turn(c, T, threats, plan)
                if r is not None: return r
        saved = GG.GRAB_BIAS; GG.GRAB_BIAS = -1e9
        try: return _choose(c, tgt, threats)
        finally: GG.GRAB_BIAS = saved
    if held(c): return animal_turn(c, GG.grapplers(c)[0])
    return _choose(c, tgt, threats)
S.choose_maneuver = choose

_act = S.act
def act(c, tgt, o):
    k = o[0] if isinstance(o, tuple) and o else None
    if k == 'strike' and ENABLED and c.grappling is not None: CT['held_strike'] += 1
    if not (isinstance(k, str) and k.startswith('tg_')): return _act(c, tgt, o)
    T = o[1]
    if T.out: return
    if k == 'tg_grab': return grapple(c, T, o[2], o[3], True)
    if k == 'tg_more': return grapple(c, T, o[2], None, False)
    if k == 'tg_squeeze':
        _, _, kind, a, s, ee = o
        if ee: c.fp -= 1
        CT[kind] += 1; T.cp -= s
        ra, rb = r3d6(), r3d6(); m = (a - ra) - (its_number(T) - rb)
        if crit_success(ra, a): s *= 2; m = max(m, a - ra)
        x = inj(kind, min(s, m), G.dr_at(T.t, 'neck' if kind == 'choke' else 'torso')) if m > 0 else 0
        if x > 0:
            if kind == 'choke': T.suff = True
            T.take(x, 'neck' if kind == 'choke' else 'torso', x > T.t.HP / 2)
        return
    if k == 'tg_down':
        _, _, a, b, s = o
        if fp_rule.fp_left_ok(c): c.fp -= 1
        T.cp -= s
        if GG.qc(a, b - s) > 0: T.prone = True; c.kneel = True; CT['down'] += 1
        return
    if k == 'tg_break':
        roll = r3d6(); sk = o[2]
        if crit_fail(roll, sk): G.crit_miss(c); return
        if not succ(roll, sk): return
        crit = crit_success(roll, sk)
        if not crit and defend(T, c, False): return
        c.cp -= max(0, roll_cp(tr_st(c, T), 0, cr(c, T))) * (2 if crit else 1)
        if c.cp < 0:
            CT['broke'] += 1; drop(c)
            if c.wants_flee: c.out = True; c.fled = True
        return
    if k == 'tg_bite':
        less = st_pen(c, strike_part(c.t)) // 2; c.dmg_mod += less            # lower ST, weaker blows
        try: S.execute_strike(c, T, o[2])
        finally: c.dmg_mod -= less
        return
S.act = act
