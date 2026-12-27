"""
GURPS 4e melee simulator, version 3.

Builds on gurps_sim2 (hit locations, B556-557 critical tables, B393 surprise, house
rulings), which is kept unchanged for reproducibility.  New here:

 1. TACTICS FROM ATTRIBUTES (inferred; edit POLICY / max_loc_penalty / coordinates).
      IN  -> what a creature can decide: target choice, maneuver menu, Deceptive
             Attack, feints, extra effort.  IN 0-3 act on fixed reflexes; IN 4+ weigh
             options by expected value.
      PR  -> how precisely it can aim: the worst hit-location penalty it may take,
             and whether it can use Deceptive Attack.
      CH  -> whether a group coordinates (focus fire on the most hurt foe).
      AR  -> equipment: AR 0-3 fight with natural weapons (unarmed crit-miss table).
      CO  -> melee skills are CO-based (campaign rule); posture-change cost.
 2. MARTIAL ARTS maneuvers (pp. 97-101, 113, 126-128): All-Out Attack (Determined,
    Double, Strong, Feint), Committed Attack (Determined, Strong), Defensive Attack,
    All-Out Defense (Increased), Evaluate (incl. countering feints and Deceptive
    Attacks), Feint, Ruse, Beat, Telegraphic Attack, Rapid Strike (-6, -3 for
    Weapon Master / Trained by a Master).
 3. CAMPAIGN OPTIONAL RULES:
      Extra Effort in Combat (B357): Feverish Defense, Mighty Blows, Flurry of Blows.
      Limiting Dodges (MA123): cumulative -1 per dodge after the first in a turn,
        Weapon Masters exempt.
      Accumulated Wounds (B420): injury to a limb/extremity accumulates; total over
        HP/2 (HP/3) cripples it, excess lost, further injury to it ignored.
      Realistic Injury - Partial Injuries (MA136): after 2xHT seconds, wounds start
        to impair (arm, leg and torso tables; HPT halves, LPT x1.5).
      Deceptive Attack needs final effective skill 10+ (MA, Move and Attack text).
    Not modelled: Bleeding (per minute), Extreme Dismemberment, grappling rules
    (Grab and Smash, Pain in Close Combat, A Matter of Inches), Targeted Attacks and
    Combinations (need technique data), Low-Tech armour/weapon-damage options.
"""
import random, math, statistics
from dataclasses import dataclass, field
import gurps_sim2 as G
from gurps_sim2 import (succ, crit_fail, crit_success, dice_dist, PEN, LIMB, EXTREMITY,
                        HEAD, allowed_locations, wound_mult, injury_cap, dr_at,
                        posture_turns, p_crit_fail, T2, crit_miss, resolve_hit,
                        initiative, LST, SST, ATH, FORT)
from gurps_sim import _dist, p_success, r3d6

# ============================================================== templates
@dataclass
class T3(T2):
    PR: int = None
    IN: int = None
    AR: int = None
    CH: int = None
    wm: bool = False            # Weapon Master / Trained by a Master
    aggressive: bool = False    # IN 1 species routine: always All-Out Attack
    SM: int = 0                 # Size Modifier: attackers add the target's SM to hit (B550)
    LST: int = None             # Lifting ST (grappling, Basic Lift); None = ST
    SST: int = None             # Striking ST (damage); None = ST
    ATH: int = None             # Athleticism (FP, effort); None = HT
    FORT: int = None            # Fortitude (toughness rolls); None = HT

    def __post_init__(self):
        if self.CO in (None, 10) and self.DX != 10:
            self.CO = self.DX
        if self.CO is None: self.CO = self.DX
        if self.PR is None: self.PR = self.DX
        if self.IN is None: self.IN = self.IQ
        if self.AR is None: self.AR = self.IQ
        if self.CH is None: self.CH = self.IQ
        self.IQ = self.IN               # tables that test "IQ" use Intellect
        if self.AR <= 3:
            self.natural = True

def upgrade3(t, **kw):
    d = {**t.__dict__, **kw}
    return T3(**d)

# ============================================================== the inferred rules
#   key = minimum IN.  Edit freely; every behaviour below reads from here.
_BASIC = ('attack',)
POLICY = {
    0: dict(name='mindless', target='random', retreat=False, chooser='reflex',
            menu=_BASIC, deceptive=False, aim='torso', extra_effort=False),
    1: dict(name='hardcoded', target='sticky', retreat=False, chooser='reflex',
            menu=_BASIC + ('aoa_det_routine',), deceptive=False, aim='torso',
            extra_effort=False),
    2: dict(name='associative', target='retaliate', retreat=True, chooser='reflex',
            menu=_BASIC + ('aoa_det_helpless',), deceptive=False, aim='torso',
            extra_effort=False),
    3: dict(name='environmental', target='retaliate', retreat=True, chooser='reflex',
            menu=_BASIC + ('committed_det', 'aoa_det_helpless', 'aod_hurt'),
            deceptive=False, aim='torso', extra_effort=False),
    4: dict(name='cause-and-effect', target='best', retreat=True, chooser='ev',
            menu=_BASIC + ('committed_det', 'committed_str', 'aoa_det', 'aoa_str',
                           'aoa_double', 'aod'),
            deceptive=True, aim='obvious', extra_effort=True),
    5: dict(name='abstract', target='best', retreat=True, chooser='ev',
            menu=_BASIC + ('committed_det', 'committed_str', 'aoa_det', 'aoa_str',
                           'aoa_double', 'aod', 'feint', 'evaluate', 'telegraphic',
                           'aoa_feint'),
            deceptive=True, aim='any', extra_effort=True),
    6: dict(name='person', target='best', retreat=True, chooser='ev',
            menu=_BASIC + ('committed_det', 'committed_str', 'aoa_det', 'aoa_str',
                           'aoa_double', 'aod', 'feint', 'evaluate', 'telegraphic',
                           'aoa_feint', 'defensive', 'ruse', 'beat', 'rapid',
                           'committed_rapid', 'aoa_rapid'),
            deceptive=True, aim='any', extra_effort=True),
}
OBVIOUS = {'torso', 'neck', 'face', 'arm', 'leg'}     # IN 4: "obvious weak spots"
RISK = 1.0                                             # weight on own safety (IN 4+)

def policy(t):
    return POLICY[max(k for k in POLICY if k <= max(0, t.IN))]

def max_loc_penalty(PR):
    """Worst hit-location penalty a creature can aim for, from its PR (Precision)
    table: PR 1-3 cannot track a moving target closely -> torso only; PR 4 limbs;
    PR 5 vitals/groin; PR 6-8 face and neck; PR 9+ anything (skull, eyes, hands)."""
    if PR <= 3: return 0
    if PR == 4: return -2
    if PR == 5: return -3
    if PR <= 8: return -5
    return -9

def can_deceive(t):
    return policy(t)['deceptive'] and t.PR >= 4

def coordinates(t):
    """CH 4+ (pack bonding and up) with IN 2+: the group focuses the most hurt foe."""
    return t.CH >= 4 and t.IN >= 2

_LOCS = {}
def locs_for(t):
    key = (t.dtype, policy(t)['aim'], t.PR)
    if key not in _LOCS:
        cap = max_loc_penalty(t.PR)
        aim = policy(t)['aim']
        ls = [l for l in allowed_locations(t.dtype) if PEN[l] >= cap]
        if aim == 'torso':
            ls = ['torso']
        elif aim == 'obvious':
            ls = [l for l in ls if l in OBVIOUS]
        _LOCS[key] = tuple(ls) or ('torso',)
    return _LOCS[key]

# ============================================================== expectations
_EI = {}
def e_inj(a, d, loc, dmg_add=0):
    """Mean injury of a normal (non-critical) landed blow."""
    key = (id(a), id(d), loc, dmg_add)
    v = _EI.get(key)
    if v is None:
        dr = dr_at(d, loc); mult = wound_mult(loc, a.dtype); cap = injury_cap(loc, d.HP)
        v = 0.0
        for s, p in dice_dist(a.dice).items():
            raw = max(s + a.add + dmg_add, (G.CR_MIN if a.dtype == 'cr' else 1))
            pen = raw - dr
            if pen > 0:
                inj = max(1, int(pen * mult))
                v += p * (min(inj, cap) if cap else inj)
        _EI[key] = v
    return v

_PC = {}
def p_crit_at(skill):
    if skill not in _PC:
        ct = 4 + (1 if skill >= 15 else 0) + (1 if skill >= 16 else 0)
        _PC[skill] = sum(_dist[3:ct + 1]) / 216
    return _PC[skill]

_SE = {}
def strike_ev(a, d, base, dfn0, dmg_add=0, telegraphic=False, n=1):
    """Best (loc, da, expected injury per attack) for a vs d.  dfn0 = d's defence
    number at Deceptive 0 (None = no defence possible)."""
    key = (id(a), id(d), base, dfn0, dmg_add, telegraphic)
    hit = _SE.get(key)
    if hit is None:
        allow_da = can_deceive(a) and not telegraphic
        best = ('torso', 0, 0.0)
        for loc in locs_for(a):
            for da in range(0, 9 if allow_da else 1):
                net = base + PEN[loc] - 2 * da + (4 if telegraphic else 0)
                crit_net = net - (4 if telegraphic else 0)
                if da and net < 10: break
                if net < 3: break
                p_hit = p_success(net)
                p_cr = min(p_crit_at(crit_net), p_hit)
                if dfn0 is None:
                    pl = p_hit
                else:
                    dfn = dfn0 - da + (2 if telegraphic else 0)
                    pl = p_cr + (p_hit - p_cr) * (1 - p_success(dfn))
                ev = pl * e_inj(a, d, loc, dmg_add) * (1 - p_crit_fail(net))
                if ev > best[2]:
                    best = (loc, da, ev)
        hit = _SE[key] = best
    return hit

_QC = {}
def contest_penalty(a_eff, d_eff):
    """Expected defence penalty from a feint-type Quick Contest (B365)."""
    key = (a_eff, d_eff)
    if key not in _QC:
        tot = 0.0
        for ra in range(3, 19):
            if not succ(ra, a_eff): continue
            ma = a_eff - ra
            for rd in range(3, 19):
                p = _dist[ra] * _dist[rd] / 46656
                if succ(rd, d_eff):
                    tot += p * max(0, ma - (d_eff - rd))
                else:
                    tot += p * max(0, ma)
        _QC[key] = tot
    return _QC[key]

def roll_contest(a_eff, d_eff):
    ra, rd = r3d6(), r3d6()
    if not succ(ra, a_eff): return 0
    ma = a_eff - ra
    if succ(rd, d_eff): return max(0, ma - (d_eff - rd))
    return max(0, ma)

def dmg_bonus(t, kind):
    if kind in ('aoa_str', 'mighty'): return max(2, t.dice)
    if kind == 'committed_str':       return 1
    if kind == 'defensive':           return -max(2, t.dice)
    return 0

# ============================================================== combatant
class C3(G.C):
    NOW = 0

    def __init__(s, t, side, i):
        super().__init__(t, side, i)
        s.fp = t.FP
        s.maneuver = 'attack'
        s.dodges = 0
        s.acc = {}; s.crippled = set(); s.wounds = []
        s.pi_atk = 0; s.pi_parry = 0; s.pi_dodge = 0; s.arm_will = False
        s.feinted = {}            # feinter name -> [penalty, round set]
        s.beat = None             # [penalty, 'parry'|'block', beater name, round set]
        s.eval_target = None; s.eval_bonus = 0
        s.recent = {}             # attacker name -> last round it attacked us
        s.last_def_vs = {}        # attacker name -> (kind, round)
        s.target = None; s.passive_run = 0

    # ---- state helpers -----------------------------------------------------
    def fp_ok(s, cost=1):
        return policy(s.t)['extra_effort'] and s.fp - cost >= s.t.FP / 3

    def hp_eff(s):
        return max(1.0, s.hp) + s.t.HP / 3

    def base_skill(s, tgt=None):
        t = s.t
        b = t.skill - (t.atk_pen if t.attacks > 1 else 0) + s.attack_skill_mod() - s.pi_atk
        if tgt is not None and s.eval_target == tgt.name:
            b += s.eval_bonus
        if tgt is not None:
            b += getattr(tgt.t, 'SM', 0)
        return b

    def update_partial_injury(s):
        """MA136 Partial Injuries, for wounds older than 2xHT seconds."""
        t = s.t; now = C3.NOW; age = 2 * FORT(t)
        arm = 0; leg = {}; torso = 0
        for rnd, loc, side, inj in s.wounds:
            if now - rnd < age: continue
            if loc == 'arm' and side == 'a': arm += inj
            elif loc == 'leg': leg[side] = leg.get(side, 0) + inj
            elif loc not in LIMB | EXTREMITY: torso += inj
        HP = t.HP
        a_pen, will = 0, False
        if ('arm', 'a') not in s.crippled and arm > 0:
            if arm <= HP / 5: a_pen = 1
            elif arm <= HP / 3: a_pen = 3
            else: a_pen = 5; will = True
        t_pen = 3 if torso > 2 * HP / 3 else 2 if torso > HP / 2 else 1 if torso > HP / 3 else 0
        lg = max(leg.values(), default=0)
        d_pen = 2 if lg > HP / 3 else 1 if lg > HP / 5 else 0
        def adj(x):
            if t.HPT: return x // 2
            if t.LPT: return math.ceil(x * 1.5)
            return x
        s.pi_atk = adj(max(a_pen, t_pen)); s.pi_parry = s.pi_atk // 2
        s.pi_dodge = adj(d_pen); s.arm_will = will

    # ---- defence ------------------------------------------------------------
    def defense_value(s, attacker, profile=None, telegraphic=False, mutate=False):
        """Best active defence vs attacker (before Deceptive Attack), or None."""
        t = s.t
        prof = profile or s.maneuver
        if prof == 'aoa' or s.exposed_to == attacker.name:
            return (None, None)
        pol = policy(t)
        retreat_ok = (pol['retreat'] and not (s.retreated or s.stunned or s.mstun or s.prone)
                      and prof not in ('committed',))
        dodge = t.dodge
        if s.hp < t.HP / 3 or s.fp < t.FP / 3:
            dodge = math.ceil(dodge / 2)
        dodge -= s.pi_dodge
        if not t.wm:
            dodge -= max(0, s.dodges)                    # Limiting Multiple Dodges
        opts = [('dodge', dodge + (3 if retreat_ok else 0))]
        weapon_hurt = (s.weapon_arm or s.funny_bone > 0) and not t.natural
        if t.parry and not weapon_hurt and prof != 'committed':
            v = (t.parry - s.parries * (2 if t.fencing else 4) - s.pi_parry
                 + ((3 if t.fencing else 1) if retreat_ok else 0))
            if s.beat and s.beat[1] == 'parry': v -= s.beat[0]
            opts.append(('parry', v + (1 if prof == 'defensive' else 0)))
        if t.block and not s.blocked and not s.shield_arm:
            v = t.block + (1 if retreat_ok else 0)
            if s.beat and s.beat[1] == 'block': v -= s.beat[0]
            opts.append(('block', v + (1 if prof == 'defensive' else 0)))
        kind, val = max(opts, key=lambda o: o[1])
        if prof == 'committed': val -= 2
        if prof == 'aod': val += 2
        val -= s.def_pen_until_turn
        if s.stunned or s.mstun: val -= 4
        if s.prone: val -= 3
        if telegraphic:
            val += 2
        else:
            f = s.feinted.get(attacker.name)
            if f:
                pen = f[0]
                if s.eval_target == attacker.name:
                    pen = max(0, pen - s.eval_bonus)      # Evaluate counters feints
                val -= pen
        if mutate:
            s.retreated = s.retreated or retreat_ok
            if kind == 'parry': s.parries += 1
            elif kind == 'block': s.blocked = True
            else: s.dodges += 1
            s.last_def_vs[attacker.name] = (kind, C3.NOW)
        return (kind, val)

    def defend(s, da, attacker, telegraphic=False, threat=0.0):
        kind, val = s.defense_value(attacker, telegraphic=telegraphic, mutate=True)
        if kind is None:
            return False
        if s.eval_target == attacker.name:               # Evaluate counters Deceptive
            da = max(0, da - s.eval_bonus)
        val -= da
        if (s.fp_ok() and val <= 13 and threat >= s.hp_eff() / 3):
            s.fp -= 1; val += 2                          # Feverish Defense
        roll = r3d6()
        if crit_fail(roll, val):
            return 'crit'                                # house rule
        return succ(roll, val)

    # ---- injury (Accumulated Wounds + wound log) -----------------------------
    def take(s, inj, loc, major=False, double_shock=False):
        t = s.t
        side = None
        if loc in LIMB | EXTREMITY:
            side = 'a' if random.random() < 0.5 else 'b'
            key = (loc, side)
            if key in s.crippled:
                return                                   # further injury ignored
            thr = t.HP / 2 if loc in LIMB else t.HP / 3
            room = int(thr) + 1 - s.acc.get(key, 0)
            inj = max(0, min(inj, room))
            if inj == 0:
                return
            s.acc[key] = s.acc.get(key, 0) + inj
            if s.acc[key] > thr:
                s.crippled.add(key); major = True
                s.cripple_side(loc, side)
        s.wounds.append((C3.NOW, loc, side, inj))
        # body of the v2 take(), minus single-blow crippling (handled above)
        s.hp -= inj
        if not t.HPT:
            s.add_shock(inj, double=double_shock)
        is_major = major or inj > t.HP / 2
        per = t.HP // 10 if t.HP >= 20 else 1
        shock_causing = (not t.HPT) and inj >= per
        if not s.out and (is_major or (loc in HEAD | {'vitals'} and shock_causing)):
            s.knockdown_roll(loc, is_major)
        while not s.dead and s.hp <= -s.dthresh * t.HP:
            if s.dthresh >= 5:
                s.dead = True
            else:
                r = r3d6()
                if not succ(r, FORT(t)):
                    if r - FORT(t) <= 2: s.out = True
                    else: s.dead = True
            s.dthresh += 1
        if s.dead:
            s.out = True
        if not s.out and s.hp < t.HP / 3:
            s.morale('third')

    def cripple_side(s, loc, side):
        if loc in ('arm', 'hand'):
            if side == 'a': s.weapon_arm = True
            elif s.t.block: s.shield_arm = True
        else:
            s.leg = True; s.prone = True

# ============================================================== decisions
def threat_ev(f, me, profile):
    kind, dfn = me.defense_value(f, profile=profile)
    return strike_ev(f.t, me.t, f.base_skill(me), dfn)[2] * f.t.attacks

def choose_target(c, cand, side_focus):
    pol = policy(c.t)
    if side_focus or pol['target'] == 'best':
        if side_focus:
            return min(cand, key=lambda f: (f.hp / f.t.HP, random.random()))
        def ttk(f):
            kind, dfn = f.defense_value(c)
            ev = strike_ev(c.t, f.t, c.base_skill(f), dfn)[2]
            return f.hp_eff() / ev if ev > 0 else 1e9
        return min(cand, key=lambda f: (ttk(f), random.random()))
    if pol['target'] == 'retaliate':
        last = [f for f in cand if c.recent.get(f.name, -99) >= C3.NOW - 1]
        if last:
            return max(last, key=lambda f: c.recent[f.name])
    if pol['target'] in ('sticky', 'retaliate'):
        if c.target is not None and c.target in cand:
            return c.target
    return random.choice(cand)

def options_ev(c, tgt, threats):
    """Expected-value table of every menu option: name -> (score, out, in)."""
    t = c.t; pol = policy(t); menu = pol['menu']
    base = c.base_skill(tgt)
    hp_t = tgt.hp_eff(); hp_me = c.hp_eff()
    _, dfn = tgt.defense_value(c)
    inc = {}
    def incoming(profile):
        if profile not in inc:
            inc[profile] = sum(threat_ev(f, c, profile) for f in threats)
        return inc[profile]
    rs = 3 if t.wm else 6
    out = {}
    def strike(mod=0, dfn_=dfn, dmg=0, tel=False, n=None):
        n = t.attacks if n is None else n
        return n * strike_ev(t, tgt.t, base + mod, dfn_, dmg, tel)[2]
    for o in menu:
        if o == 'attack':           out[o] = (strike(), 'attack')
        elif o == 'committed_det':  out[o] = (strike(2), 'committed')
        elif o == 'committed_str':  out[o] = (strike(dmg=1), 'committed')
        elif o == 'aoa_det':        out[o] = (strike(4), 'aoa')
        elif o == 'aoa_str':        out[o] = (strike(dmg=dmg_bonus(t, 'aoa_str')), 'aoa')
        elif o == 'aoa_double':     out[o] = (strike(n=t.attacks + 1), 'aoa')
        elif o == 'defensive':      out[o] = (strike(dmg=dmg_bonus(t, 'defensive')), 'defensive')
        elif o == 'telegraphic':    out[o] = (strike(tel=True), 'attack')
        elif o == 'rapid':          out[o] = (strike(-rs, n=t.attacks + 1), 'attack')
        elif o == 'committed_rapid':out[o] = (strike(2 - rs, n=t.attacks + 1), 'committed')
        elif o == 'aoa_rapid':      out[o] = (strike(4 - rs, n=t.attacks + 1), 'aoa')
        elif o == 'aod':            out[o] = (0.0, 'aod')
        elif o in ('feint', 'aoa_feint', 'ruse', 'beat', 'evaluate'):
            if dfn is None:
                continue
            if o in ('feint', 'aoa_feint'):
                pen = contest_penalty(base, tgt.t.skill)
            elif o == 'ruse':
                a_eff = base - t.CO + t.IN
                d_eff = max(tgt.t.skill, tgt.t.skill - tgt.t.CO + tgt.t.Per, tgt.t.tactics_skill)
                pen = contest_penalty(a_eff, d_eff)
            elif o == 'beat':
                lv = tgt.last_def_vs.get(c.name)
                if not lv or lv[0] not in ('parry', 'block') or lv[1] < C3.NOW - 1:
                    continue
                pen = contest_penalty(base - t.CO + SST(t),
                                      max(tgt.t.skill, tgt.t.skill - tgt.t.CO + SST(tgt.t)))
            else:
                pen = 0
            if o == 'evaluate':
                boosted = strike(min(3, c.eval_bonus + 1) - (c.eval_bonus if c.eval_target == tgt.name else 0))
            else:
                boosted = strike(0, dfn - int(round(pen)))
            if o == 'aoa_feint':
                out[o] = (boosted, 'aoa')
            else:
                out[o] = (0.9 * boosted / 2, 'attack')    # pays off next turn
    # Value in future damage per turn: removing x of the target's HP removes x/hp of
    # its damage stream (D_t); losing y of my HP removes y/hp of mine (D_me).  So a
    # creature that cannot hurt anything has nothing to protect, and one facing a
    # harmless foe has nothing to gain by turtling.
    who = tgt.target if (tgt.target is not None and not tgt.target.out) else c
    D_t = threat_ev(tgt, who, who.maneuver) if who is not c else threat_ev(tgt, c, 'attack')
    D_me = out['attack'][0] if 'attack' in out else 0.0
    table = {}
    for o, (ev, prof) in out.items():
        inc_o = incoming(prof)
        score = ((1 - math.exp(-ev / hp_t)) * D_t
                 - RISK * (1 - math.exp(-inc_o / hp_me)) * D_me
                 + 0.01 * (ev - inc_o))           # smooth: no ties once a blow can kill
        table[o] = (score, ev, prof)
    return table

def choose_maneuver(c, tgt, threats):
    t = c.t; pol = policy(t)
    if pol['chooser'] == 'reflex':
        helpless = tgt.stunned or tgt.mstun or tgt.prone
        if 'aoa_det_routine' in pol['menu'] and t.aggressive:
            return 'aoa_det', 'aoa'
        if 'aod_hurt' in pol['menu'] and c.hp < t.HP / 3 and threats and c.passive_run < 2:
            return 'aod', 'aod'
        if 'aoa_det_helpless' in pol['menu'] and helpless:
            return 'aoa_det', 'aoa'
        if 'committed_det' in pol['menu']:
            _, dfn = tgt.defense_value(c)
            if dfn is not None and p_success(dfn) > 0.6:
                return 'committed_det', 'committed'
        return 'attack', 'attack'
    table = options_ev(c, tgt, threats)
    if c.passive_run >= 2:                              # no endless stalling
        table = {o: v for o, v in table.items()
                 if o not in ('aod', 'feint', 'ruse', 'beat', 'evaluate')} or table
    o = max(table, key=lambda k: (table[k][0], random.random()))
    return o, table[o][2]

# ============================================================== execution
def execute_strike(c, tgt, mod=0, dmg=0, tel=False, feint_now=0):
    t = c.t
    if tgt.out or c.out:
        return
    base = c.base_skill(tgt) + mod
    _, dfn = tgt.defense_value(c, telegraphic=tel)
    if dfn is not None and feint_now:
        dfn -= feint_now
    loc, da, ev = strike_ev(t, tgt.t, base, dfn, dmg, tel)
    net = base + PEN[loc] - 2 * da + (4 if tel else 0)
    crit_net = net - (4 if tel else 0)
    tgt.recent[c.name] = C3.NOW
    if c.eval_target == tgt.name:
        c.eval_target = None; c.eval_bonus = 0          # Evaluate bonus is spent
    if net < 3: return   # no roll below effective skill 3 (House Rulings)
    roll = r3d6()
    if crit_fail(roll, net):
        tgt.feinted.pop(c.name, None); crit_miss(c); return
    if not succ(roll, net):
        tgt.feinted.pop(c.name, None); return
    crit = crit_success(roll, crit_net)
    if not crit:
        if feint_now:
            tgt.def_pen_until_turn += feint_now
        threat = e_inj(t, tgt.t, loc, dmg)
        res = tgt.defend(da, c, telegraphic=tel, threat=threat)
        if feint_now:
            tgt.def_pen_until_turn -= feint_now
        tgt.feinted.pop(c.name, None)                   # a feint covers one attack
        if res == 'crit': crit = True
        elif res: return
    tgt.feinted.pop(c.name, None)
    c.dmg_mod -= dmg
    try:
        resolve_hit(c, tgt, loc, crit)
    finally:
        c.dmg_mod += dmg

def act(c, tgt, o):
    t = c.t
    rs = 3 if t.wm else 6
    if c.fp_ok(2) and o in ('rapid', 'committed_rapid', 'aoa_rapid'):
        c.fp -= 2; rs = rs // 2                         # Flurry of Blows
    def mighty(o_dmg):
        if o.startswith('aoa') or not c.fp_ok():
            return o_dmg
        b = dmg_bonus(t, 'mighty')
        if getattr(c, '_mighty_always', False):         # IN 3 on a Committed Attack (GM, 2026-12-16)
            c.fp -= 1; return o_dmg + b
        _, dfn = tgt.defense_value(c)
        plain = strike_ev(t, tgt.t, c.base_skill(tgt), dfn, o_dmg)[2]
        boosted = strike_ev(t, tgt.t, c.base_skill(tgt), dfn, o_dmg + b)[2]
        if boosted > 1.25 * plain + 0.1:
            c.fp -= 1; return o_dmg + b                 # Mighty Blows
        return o_dmg
    if o in ('feint', 'ruse', 'beat', 'evaluate', 'aod'):
        c.passive_run += 1
    else:
        c.passive_run = 0
    if o != 'evaluate' and c.eval_target != (tgt.name if tgt else None):
        c.eval_target = None; c.eval_bonus = 0
    if o == 'aod':
        return
    if o == 'evaluate':
        if c.eval_target == tgt.name: c.eval_bonus = min(3, c.eval_bonus + 1)
        else: c.eval_target, c.eval_bonus = tgt.name, 1
        return
    if o == 'feint':
        pen = roll_contest(c.base_skill(tgt), tgt.t.skill)
        if pen: tgt.feinted[c.name] = [pen, C3.NOW]
        return
    if o == 'ruse':
        pen = roll_contest(c.base_skill(tgt) - t.CO + t.IN,
                           max(tgt.t.skill, tgt.t.skill - tgt.t.CO + tgt.t.Per, tgt.t.tactics_skill))
        if pen: tgt.feinted[c.name] = [pen, C3.NOW]
        return
    if o == 'beat':
        lv = tgt.last_def_vs.get(c.name)
        pen = roll_contest(c.base_skill(tgt) - t.CO + SST(t),
                           max(tgt.t.skill, tgt.t.skill - tgt.t.CO + SST(tgt.t)))
        if pen and lv: tgt.beat = [pen, lv[0], c.name, C3.NOW]
        return
    n = t.attacks
    if o == 'attack':          [execute_strike(c, tgt, dmg=mighty(0)) for _ in range(n)]
    elif o == 'telegraphic':   [execute_strike(c, tgt, tel=True, dmg=mighty(0)) for _ in range(n)]
    elif o == 'committed_det': [execute_strike(c, tgt, 2, mighty(0)) for _ in range(n)]
    elif o == 'committed_str': [execute_strike(c, tgt, 0, mighty(1)) for _ in range(n)]
    elif o == 'defensive':     [execute_strike(c, tgt, 0, mighty(dmg_bonus(t, 'defensive'))) for _ in range(n)]
    elif o == 'aoa_det':       [execute_strike(c, tgt, 4) for _ in range(n)]
    elif o == 'aoa_str':       [execute_strike(c, tgt, 0, dmg_bonus(t, 'aoa_str')) for _ in range(n)]
    elif o == 'aoa_mighty':                             # All-Out (Determined) with Mighty Blows
        c.fp -= 1; [execute_strike(c, tgt, 4, dmg_bonus(t, 'mighty')) for _ in range(n)]
    elif o == 'aoa_double':    [execute_strike(c, tgt) for _ in range(n + 1)]
    elif o == 'rapid':         [execute_strike(c, tgt, -rs, mighty(0)) for _ in range(n + 1)]
    elif o == 'committed_rapid': [execute_strike(c, tgt, 2 - rs, mighty(0)) for _ in range(n + 1)]
    elif o == 'aoa_rapid':     [execute_strike(c, tgt, 4 - rs) for _ in range(n + 1)]
    elif o == 'aoa_feint':
        pen = roll_contest(c.base_skill(tgt), tgt.t.skill)
        [execute_strike(c, tgt, feint_now=pen) for _ in range(n)]

# ============================================================== surprise / fight
def apply_surprise(cs, amb):
    victims = [c for c in cs if c.side != amb]
    ambushers = [c for c in cs if c.side == amb]
    cr_stunned = False
    if any(c.t.CR for c in victims):
        ra, iq_a = initiative(ambushers); rv, iq_v = initiative(victims)
        if iq_a > iq_v: ra += 1
        elif iq_v > iq_a: rv += 1
        cr_stunned = ra > rv
    hit = False
    for c in victims:
        if c.t.CR:
            if cr_stunned: c.mstun = True; c.total_surprise = False; hit = True
        else:
            c.mstun = True; c.total_surprise = True; hit = True
            c.freeze = random.randint(1, 6)
    return hit

CAP = 3             # attackers per target per second (+SM); None = no cap (GM 2026-11-25)

def fight(side_a, side_b, cap=None, ambush=None, max_rounds=3000, trace=None):
    if cap is None: cap = CAP if CAP is not None else 99
    cs = [C3(t, 0, i) for i, t in enumerate(side_a)] + [C3(t, 1, i) for i, t in enumerate(side_b)]
    surprised = False
    if ambush:
        amb = 0 if ambush == 'A' else 1
        nts = [c.t.notice for c in cs if c.side == amb and getattr(c.t, 'notice', None) is not None]
        if nts:
            # a non-hider: he notices it on a Vision roll (GM 2026-12-27); a miss lets it ambush
            r = r3d6()
            if not (r <= 4 or r <= min(16, max(nts))):
                surprised = apply_surprise(cs, amb)
        else:
            amb_m = min(c.t.stealth - r3d6() for c in cs if c.side == amb)
            def_m = max(c.t.Per - r3d6() for c in cs if c.side != amb)
            if amb_m > def_m:
                surprised = apply_surprise(cs, amb)
    rnd = 0
    while rnd < max_rounds:
        rnd += 1; C3.NOW = rnd
        order = sorted([c for c in cs if not c.out],
                       key=lambda c: (-c.t.speed, -c.t.DX, random.random()))
        engaged = {}
        for c in order:
            if c.out:
                continue
            t = c.t
            c.parries = 0; c.blocked = c.retreated = False; c.dodges = 0
            c.cur_shock = 0 if t.HPT else min(c.shock_cap, c.shock)
            c.shock = 0; c.shock_cap = 4
            c.def_pen_until_turn = 0; c.exposed_to = None
            c.atk_pen_now = c.atk_pen_next; c.atk_pen_next = 0
            if c.funny_bone > 0: c.funny_bone -= 1
            c.maneuver = 'attack'
            for f in cs:                                 # my feints / Beat expire now
                if f.side != c.side:
                    fe = f.feinted.get(c.name)
                    if fe and fe[1] < rnd: del f.feinted[c.name]
                    if f.beat and f.beat[2] == c.name and f.beat[3] < rnd: f.beat = None
            c.update_partial_injury()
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
                if succ(r3d6(), FORT(t)): c.stunned = False
                continue
            if c.lose_turns > 0:
                c.lose_turns -= 1; continue
            if c.prone and not c.leg and not getattr(c, 'grappled_by', None) and not getattr(t, 'cant_stand', False):
                c.getting_up += 1
                if c.getting_up >= posture_turns(t):
                    c.prone = False; c.getting_up = 0
                continue
            if c.arm_will and not succ(r3d6(), t.Will + (3 if t.HPT else 0) - (4 if t.LPT else 0)):
                continue                                 # arm hurts too much: Do Nothing
            foes = [f for f in cs if f.side != c.side and not f.out]
            if not foes:
                break
            cand = [f for f in foes
                    if len(engaged.get(f.name, ())) < cap + max(0, getattr(f.t, 'SM', 0))
                    or c.name in engaged.get(f.name, ())]
            if not cand:
                continue
            tgt = choose_target(c, cand, coordinates(t))
            c.target = tgt
            engaged.setdefault(tgt.name, set()).add(c.name)
            threats = [f for f in foes if c.recent.get(f.name, -99) >= rnd - 1] or [tgt]
            o, prof = choose_maneuver(c, tgt, threats)
            c.maneuver = prof
            if trace is not None: trace.append((rnd, c.name, o, tgt.name))
            act(c, tgt, o)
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

def run(a, b, n=1000, **kw):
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

# ============================================================== builds
from gurps_sim import KNIGHT, SWASH, BARB, ORC, GOBLIN, OGRE, SPEAR, CANNON, TANK
KNIGHT3 = upgrade3(KNIGHT, CO=13, PR=13, IN=10, AR=10, CH=10)
SWASH3 = upgrade3(SWASH, attacks=1, atk_pen=0, wm=True, CO=15, PR=15, IN=11, AR=11, CH=11,
                  swinging=False)
BARB3 = upgrade3(BARB, CO=12, PR=12, IN=10, AR=10, CH=10)
ORC3 = upgrade3(ORC, CO=11, PR=11, IN=9, AR=9, CH=9)
GOBLIN3 = upgrade3(GOBLIN, CO=12, PR=12, IN=10, AR=10, CH=10, swinging=False)
OGRE3 = upgrade3(OGRE, CO=10, PR=9, IN=7, AR=7, CH=7, resistant_weapon=True)
WOLF3 = T3('Wolf', 10, 12, 4, 12, 10, 11, 14, 12, 6.0, 9, 14, 1, 1, 'cut',
           dodge=9, DR=1, CO=12, PR=10, IN=4, AR=0, CH=4, stealth=13)
BOAR3 = T3('Boar', 14, 10, 3, 13, 16, 12, 12, 13, 5.5, 7, 12, 1, 3, 'cut',
           dodge=8, DR=2, CO=10, PR=6, IN=2, AR=0, CH=3, stealth=9)
PARTY3 = [KNIGHT3, SWASH3, BARB3]
