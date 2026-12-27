"""
Grappling, kicks and improvised fist loads for gurps_sim3 (bare-handed reference PC).

Rules (Basic Set B370-371, Martial Arts as cited):
  Grab       attack vs CO (untrained: no grappling skill); target's SM applies; hit location
             torso.  PCs use Committed Attack (Determined) +2 (MA99; Brawling at DX level
             qualifies, MA113).  Target may Dodge (animals cannot parry).
  Grappled   -4 DX: attacks at -4, Dodge -1, Parry/Block -2, no retreat (MA121).  Cannot
             change posture (MA121), so a grappled animal on the ground stays down.
             The grappler cannot parry with the holding hands or retreat (MA121-122).
  Takedown   Quick Contest, each side's best of ST or DX (grappled DX -4).  PC adds +2 for
             Committed (Determined) to DX or +1 (Strong) to ST (MA102).
  Pin        target must be lying down.  Quick Contest of ST (+1 Committed Strong).
  Break free Quick Contest of ST; grappler +5 for two hands, +10 if pinned (B371).
  SM         larger side +3 per point of SM difference, in pins only (GM ruling
             2026-11-05: SM bonus applies only to pins unless a rule says otherwise).
  Spines     anyone grappling a spined animal takes its spine damage each turn (MA116);
             an unarmed hit on one also hurts the striker's hand or foot [ASSUMPTION,
             after B88].  IN 6 PCs do not try to grapple spined animals.
  Helpers    each extra PC grappling the same target adds +2 per arm (+4) to takedown,
             pin and resisting break free (Extra Arms, MA115-116).  [ASSUMPTION: treats
             several grapplers like one creature with extra arms]
  Pinned     = restrained: counted out of the fight while held.  It rolls to break free
             each turn on its pinner's turn; a pinner taken out releases it.
  Kicks      Brawling-2, thrust cr (B271).  Stamp Kick vs a lying foe: Brawling-3,
             thrust+1 (MA80-81).  Punching a lying foe from standing: -2 (MA98).
  Rock       fist load (as brass knuckles, MA213): +1 punch damage; that hand cannot
             grapple, so a rock-holder punches and kicks only.  [SIMPLIFIED]
  Morale     Cowardice checks on the first INJURING hit and below 1/3 HP (house rule).
             An animal that panics while grappled tries to break free, then flees.
Not modelled: strangling (needs neck grapple at -5 and ST vs HT, rarely viable at ST 6),
Kiss the Wall / Grab and Smash (needs a hard surface; on sand nothing to smash against),
Harsh Realism for Unarmed (no target here has DR 3+), animals grappling PCs.
"""
import random, math
from functools import lru_cache
from dataclasses import replace
import gurps_sim2 as G
from gurps_sim2 import LST
import gurps_sim3 as S
import erg_trail as E
from gurps_sim3 import C3, T3
from gurps_sim import r3d6, p_success, _dist

# ------------------------------------------------------------------ contests
@lru_cache(maxsize=None)
def p_qc(a, d):
    """P(side a wins a Quick Contest): better margin wins, equal margin = tie (B348)."""
    tot = 0
    for ra in range(3, 19):
        for rd in range(3, 19):
            if (a - ra) > (d - rd):
                tot += _dist[ra] * _dist[rd]
    return tot / 46656

def qc(a, d):
    return (a - r3d6()) - (d - r3d6())

def sm_bonus(me, other):
    return 3 * max(0, getattr(me.t, 'SM', 0) - getattr(other.t, 'SM', 0))

def grapplers(s):
    gb = getattr(s, 'grappled_by', None)
    if not gb: return []
    alive = [g for g in gb if not (g.out and not getattr(g, 'busy_pin', False)) and g.grappling is s]
    for g in list(gb):
        if g not in alive: gb.discard(g)
    return alive

def release(target):
    for g in list(getattr(target, 'grappled_by', ()) or ()):
        if g.grappling is target:
            g.grappling = None; g.busy_pin = False
    target.grappled_by = set()
    if getattr(target, 'pinned', False):
        target.pinned = False
        if not target.dead and target.hp > 0:
            target.out = False; target.prone = True

def hold_side(target, ref, kind):
    """Grappler side's effective number in a contest vs target."""
    gs = grapplers(target)
    if not gs: return None
    best = max(gs, key=lambda g: LST(g.t))
    extra = 4 * (len(gs) - 1)
    sm = sm_bonus(best, target)                        # SM counts only for pins
    if kind == 'takedown':
        return max(LST(best.t) + 1, best.t.CO + 2) + extra
    if kind == 'pin':
        return LST(best.t) + 1 + extra + sm
    if kind == 'resist':
        return LST(best.t) + (10 if target.pinned else 5) + extra

def target_side(target, kind, holder):
    t = target.t
    if kind == 'takedown':
        return max(LST(t), t.CO - 4)
    if kind == 'pin':
        return LST(t) + sm_bonus(target, holder)
    return LST(t)                                            # break free

# ------------------------------------------------------------------ patches
_orig_base = C3.base_skill
def base_skill(s, tgt=None):
    b = _orig_base(s, tgt)
    if grapplers(s): b -= 4                                # grappled: -4 DX
    if tgt is not None and tgt.prone and getattr(s.t, 'human', False) and getattr(s, 'mode', 'punch') == 'punch':
        b -= 2                                             # stoop to punch a lying foe
    return b
C3.base_skill = base_skill

_orig_dv = C3.defense_value
def defense_value(s, attacker, profile=None, telegraphic=False, mutate=False):
    if getattr(s, 'pinned', False):
        return (None, None)
    held = bool(grapplers(s)); holding = getattr(s, 'grappling', None) is not None
    if not (held or holding):
        return _orig_dv(s, attacker, profile, telegraphic, mutate)
    saved_r, saved_t = s.retreated, s.t
    s.retreated = True                                     # no retreat either way
    if holding:
        s.t = s.t_noparry
    try:
        kind, val = _orig_dv(s, attacker, profile, telegraphic, mutate)
    finally:
        s.t = saved_t; s.retreated = saved_r
    if kind and held:
        val -= 1 if kind == 'dodge' else 2
    return kind, val
C3.defense_value = defense_value

def morale(s, trigger):
    if not s.t.cowardice or s.side != 1 or s.out:
        return
    if trigger == 'hit':
        if s.morale_hit_done: return
        s.morale_hit_done = True
    else:
        if s.morale_third_done: return
        s.morale_third_done = True
    if r3d6() > s.t.cowardice:
        if grapplers(s): s.wants_flee = True
        else: s.out = True; s.fled = True
G.C.morale = morale

_orig_take = C3.take
def take(s, inj, loc, major=False, double_shock=False):
    _orig_take(s, inj, loc, major, double_shock)
    if s.out and getattr(s, 'grappling', None) is not None:
        tgt = s.grappling; s.grappling = None; s.busy_pin = False
        if tgt.grappled_by: tgt.grappled_by.discard(s)
        if not grapplers(tgt): release(tgt)
C3.take = take

_orig_init = C3.__init__
def __init__(s, t, side, i):
    _orig_init(s, t, side, i)
    s.grappling = None; s.grappled_by = set(); s.pinned = False
    s.wants_flee = False; s.busy_pin = False; s.mode = 'punch'
    s.t_noparry = replace(t, parry=0) if t.parry else t
    s.t_punch = t
    s.t_kick = getattr(t, 'kick_t', None); s.t_stamp = getattr(t, 'stamp_t', None)
    s.t_trample = getattr(t, 'trample_t', None)
C3.__init__ = __init__
CUR = []
_orig_ci = C3.__init__
def _reg_init(s, t, side, i):
    _orig_ci(s, t, side, i); CUR.append(s)
C3.__init__ = _reg_init
_orig_fight = S.fight
def fight(*a, **kw):
    CUR.clear()
    return _orig_fight(*a, **kw)
S.fight = fight

# ------------------------------------------------------------------ decisions
STATS = {'pins': 0, 'escapes': 0, 'grabs': 0}
OUT_ON_PIN = True         # finish.py turns this off: a pinned animal isn't incapacitated
GRAB_BIAS = 0.0           # test hook: +big forces grabs, -big forbids them
FEVERISH = lambda T: 0     # extra-effort bonus on a grab defence; fp_rule replaces it

def grab_skill(c, tgt):
    return _orig_base(c, tgt) - c.t.skill + c.t.CO + 2   # CO + SM + mods, Committed Det.

def grab_value(c, tgt):
    """P(grab lands) x P(it ends in a pin before the target breaks free)."""
    _, dfn = tgt.defense_value(c, profile=None)
    sk = grab_skill(c, tgt) - (4 if grapplers(c) else 0)
    p_land = p_success(sk) * (1 - (p_success(dfn) if dfn is not None else 0))
    # free allies will pile on (fix 2026-11-07: counting only current grapplers made a
    # first grab on anything strong look hopeless, so PCs punched where grabbing won)
    free = [a for a in CUR if a.side == c.side and a is not c and not a.out
            and getattr(a, 'grappling', None) is None and not a.busy_pin]
    helpers = list(grapplers(tgt)) + free
    n = len(helpers) + 1
    best_st = max([LST(c.t)] + [LST(g.t) for g in helpers])
    extra = 4 * (n - 1); sm_me = 3 * max(0, c.t.SM - tgt.t.SM); sm_t = 3 * max(0, tgt.t.SM - c.t.SM)
    td = p_qc(max(best_st + 1, c.t.CO + 2) + extra, max(LST(tgt.t), tgt.t.CO - 4))
    pn = p_qc(best_st + 1 + extra + sm_me, LST(tgt.t) + sm_t)
    br = p_qc(LST(tgt.t), best_st + 5 + extra)
    if tgt.prone: td = 1.0
    q = (td / (td + br + 1e-9)) * (pn / (pn + br + 1e-9))
    return p_land, q

def morale_value(c, tgt, ev):
    """IN 6 humans know animals spook: value of a blow that may trigger the first-injury
    Cowardice check, in the same units as options_ev scores (fraction of D_t removed)."""
    cow = tgt.t.cowardice
    if not cow or tgt.morale_hit_done or ev <= 0:
        return 0.0
    from gurps_sim2 import dice_dist, dr_at
    t = c.t; dr = dr_at(tgt.t, 'torso')
    p_pen = sum(p for s_, p in dice_dist(t.dice).items() if max(s_ + t.add, G.CR_MIN if t.dtype == 'cr' else 1) - dr > 0)
    e_t = S.e_inj(t, tgt.t, 'torso')
    if e_t <= 0 or p_pen <= 0:
        return 0.0
    p_injure = min(1.0, ev * p_pen / e_t)
    p_flee = 1 - sum(_dist[3:cow + 1]) / 216
    who = tgt.target if (tgt.target is not None and not tgt.target.out) else c
    D_t = S.threat_ev(tgt, who, who.maneuver) if who is not c else S.threat_ev(tgt, c, 'attack')
    return p_injure * p_flee * D_t

def _with_mode(c, mode):
    c.mode = mode
    c.t = {'punch': c.t_punch, 'kick': c.t_kick, 'stamp': c.t_stamp, 'trample': c.t_trample}[mode]

TRAMPLE = True            # B404 (GM, 2026-12-19)
def can_trample(c, tgt):
    """Trampling (B404): his SM exceeds the victim's by 2 or more, or by 1 if it lies prone and he doesn't."""
    if not TRAMPLE or c.prone: return False
    d = c.t_punch.SM - tgt.t.SM
    return d >= 2 or (d >= 1 and tgt.prone)

def pc_choose(c, tgt, threats):
    g = c.grappling
    if g is not None:
        if g.out and not g.pinned:
            release(g) if not grapplers(g) else None
            c.grappling = None
        elif g.pinned and c.busy_pin:
            biters = [f for f in CUR if f.side != c.side and not f.out
                      and c.recent.get(f.name, -99) >= C3.NOW - 1]
            free_allies = [a for a in CUR if a.side == c.side and a is not c and not a.out
                           and not a.busy_pin]
            if biters and not free_allies:               # let go and fight back
                release(g); c.grappling = None
            else:
                return ('hold', g), 'attack'
        elif g.pinned:                                   # a helper: the pinner has it
            g.grappled_by.discard(c); c.grappling = None
        else:
            return (('pin' if g.prone else 'takedown'), g), 'committed'
    best = None
    for mode in ('punch', 'kick', 'stamp', 'trample'):
        tt = getattr(c, 't_' + mode)
        if tt is None or (mode == 'stamp' and not tgt.prone): continue
        if mode == 'trample' and not can_trample(c, tgt): continue
        _with_mode(c, mode)
        table = S.options_ev(c, tgt, threats)
        sc = {k: v[0] + morale_value(c, tgt, v[1]) for k, v in table.items()}
        o = max(sc, key=lambda k: (sc[k], random.random()))
        if best is None or sc[o] > best[0]:
            best = (sc[o], ('strike', mode, o), table[o][2])
    _with_mode(c, 'punch')
    if getattr(c.t, 'can_grapple', False) and not tgt.pinned and not getattr(tgt.t, 'spines', None):
        p_land, q = grab_value(c, tgt)
        who = tgt.target if (tgt.target is not None and not tgt.target.out) else c
        D_t = S.threat_ev(tgt, who, who.maneuver) if who is not c else S.threat_ev(tgt, c, 'attack')
        score = p_land * q * D_t
        # opportunity cost: a pinner is tied up, so it gives up its blows (and the
        # chance to spook) against the other animals already attacking it
        others = [f for f in CUR if f.side != c.side and not f.out and f is not tgt]
        free_allies = [a for a in CUR if a.side == c.side and a is not c and not a.out
                       and not a.busy_pin]
        H = 3 if len(free_allies) >= len(others) else 10
        for f in others:
            tb = S.options_ev(c, f, threats)
            score -= H * max(v[0] + morale_value(c, f, v[1]) for v in tb.values()) * p_land * q
        score += GRAB_BIAS
        if best is None or score > best[0]:
            best = (score, ('grab', tgt), 'committed')
    return best[1], best[2]

def animal_choose(c, tgt, threats):
    gs = grapplers(c)
    if not gs:
        return None
    holder = max(gs, key=lambda g: LST(g.t))
    p_br = p_qc(target_side(c, 'break', holder), hold_side(c, holder, 'resist'))
    if c.wants_flee or p_br >= 0.3:
        return ('break', holder), 'attack'
    return ('bite', random.choice(gs)), ('aoa' if AOA_WHEN_HELD and c.t.IN >= 2 else 'attack')

_orig_choose = S.choose_maneuver
def choose_maneuver(c, tgt, threats):
    if getattr(c.t, 'human', False):
        return pc_choose(c, tgt, threats)
    r = animal_choose(c, tgt, threats)
    if r is not None:
        return r
    return _orig_choose(c, tgt, threats)
S.choose_maneuver = choose_maneuver

_orig_act = S.act
def act(c, tgt, o):
    if isinstance(o, str):
        return _orig_act(c, tgt, o)
    kind = o[0]
    if kind == 'strike':
        _, mode, sub = o
        _with_mode(c, mode)
        try:
            _orig_act(c, tgt, sub)
        finally:
            _with_mode(c, 'punch')
        return
    if kind == 'grab':
        T = o[1]
        if T.out: return
        _, dfn = T.defense_value(c)
        sk = grab_skill(c, T)
        if sk < 3: return   # no roll below effective skill 3 (House Rulings)
        roll = r3d6()
        if G.crit_fail(roll, sk):
            G.crit_miss(c); return
        if not G.succ(roll, sk): return
        if not G.crit_success(roll, sk):
            kind_d, val = T.defense_value(c, mutate=True)
            fv = FEVERISH(T) if kind_d is not None else 0
            if kind_d is not None and val + fv >= 3 and G.succ(r3d6(), val + fv):
                return
        T.grappled_by.add(c); c.grappling = T; STATS['grabs'] += 1
        return
    T = o[1]
    if kind == 'takedown':
        if qc(hold_side(T, c, 'takedown'), target_side(T, 'takedown', c)) > 0:
            T.prone = True; T.getting_up = 0
        return
    if kind == 'pin':
        if not T.prone: return
        if qc(hold_side(T, c, 'pin'), target_side(T, 'pin', c)) > 0:
            T.pinned = True; T.out = OUT_ON_PIN; c.busy_pin = True; STATS['pins'] += 1
        return
    if kind == 'hold':                                   # pinned target tries to escape
        if qc(target_side(T, 'break', c), hold_side(T, c, 'resist')) > 0:
            STATS['escapes'] += 1
            release(T)
            if T.wants_flee: T.out = True; T.fled = True
        return
    if kind == 'break':
        holder = o[1]
        if qc(target_side(c, 'break', holder), hold_side(c, holder, 'resist')) > 0:
            release(c)
            if c.wants_flee: c.out = True; c.fled = True
        return
    if kind == 'bite':
        # held, it has nothing left to dodge but the holder's contests, which allow no defense: All-Out (+4)
        S.execute_strike(c, o[1], 4 if (AOA_WHEN_HELD and c.t.IN >= 2) else 0)
        return
S.act = act
AOA_WHEN_HELD = False      # switch, off until the GM rules (2026-12-28)

# ------------------------------------------------------------------ reference PC
BRAWLING = False          # GM, 2026-12-26: the Cripple has no Brawling (unarmed attacks at CO)
def pc6(kit='bare'):
    """All stats 6; no Brawling since 2026-12-26 (punch at CO 6, kick at CO-2, unarmed parry
    (CO/2)+3; no Stamp Kick, a Brawling technique).  kit: 'bare' (punch, kick, grapple) or 'rock'
    (fist-load punch 1d-4, kick; no grappling with the rock hand)."""
    add = -4 if kit == 'rock' else -5
    t = T3('PC6', 6, 6, 6, 6, 6, 6, 6, 6, 3.0, 6, 6, 1, add, 'cr',
           parry=6, dodge=6, DR=0, stealth=1, CO=6, PR=6, IN=6, AR=6, CH=6, natural=True)
    t.human = True
    t.can_grapple = kit == 'bare'
    t.kick_t = replace(t, skill=4, add=-4)               # DX(CO)-2, thr cr (B271)
    t.kick_t.human = True; t.kick_t.can_grapple = t.can_grapple
    if BRAWLING:
        t.stamp_t = replace(t, skill=3, add=-3)          # Stamp Kick: Brawling-3, thr+1
        t.stamp_t.human = True; t.stamp_t.can_grapple = t.can_grapple
    else:
        t.stamp_t = None
    t.trample_t = replace(t, skill=6, add=-4)           # Trampling (B404): higher of DX or Brawling, thrust cr
    t.trample_t.human = True; t.trample_t.can_grapple = t.can_grapple; t.trample_t.trample = True
    return t

def run(a, b, n=1000, **kw):
    for k in STATS: STATS[k] = 0
    r = S.run(a, b, n=n, **kw)
    r.update({k: v / n for k, v in STATS.items()})
    return r


# ------------------------------------------------------------------ spines
def spine_hit(victim, spined, loc):
    sp = getattr(spined.t, 'spines', None)
    if not sp or victim.out:
        return
    raw = G.roll_dice(sp[0], sp[1])
    pen = max(0, raw - G.dr_at(victim.t, loc))
    if pen > 0:
        inj = max(1, int(pen * G.wound_mult(loc, 'imp')))
        cap = G.injury_cap(loc, victim.t.HP)
        victim.take(min(inj, cap) if cap else inj, loc)

_orig_resolve = S.resolve_hit
def resolve_hit(c, tgt, loc, crit):
    _orig_resolve(c, tgt, loc, crit)
    if getattr(c.t, 'human', False) and getattr(tgt.t, 'spines', None):
        spine_hit(c, tgt, 'foot' if getattr(c, 'mode', 'punch') in ('kick', 'stamp', 'trample') else 'hand')
S.resolve_hit = resolve_hit

_orig_act2 = S.act
def act_spines(c, tgt, o):
    g = getattr(c, 'grappling', None)
    if g is not None and getattr(g.t, 'spines', None):
        spine_hit(c, g, 'arm')                           # holding a spined animal
    return _orig_act2(c, tgt, o)
S.act = act_spines

def build7(s, ST, hpx=0):
    """erg_trail.build plus fixed attack damage and spines, when the species has them."""
    t = E.build(s, ST, hpx)
    if s.get('fixed'):
        t.dice, t.add = s['fixed']
    t.spines = s.get('spines')
    return t
