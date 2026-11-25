"""Realistic Injury, Partial Injuries (MA136), audited 2026-11-23.

The sim already aged wounds (2 x Fortitude seconds) and applied the arm / leg / torso tables
to everyone.  This module fixes four gaps found against the page, switchable for comparison:

  PI_MODE = 'current'  as published (the old implementation)
            'fixed'    with the fixes below
            'off'      no Partial Injuries at all

Fixes:
  1. Animals don't attack with an arm: a quadruped's 'arm' hit is a foreleg, so it counts
     toward the leg table (Dodge), not as an attack penalty.  Their attack penalty comes
     from the torso table only.
  2. Grabs and takedowns use both arms ("including two-handed tasks"): the worse arm counts,
     not just the striking arm.
  3. DX-based grappling contests (the CO option in a takedown, for either side) take the
     torso/arm DX penalty.  ST-based contests don't (it's a DX penalty).
  4. Kicks take the leg table (-1 standing with the good leg once either leg is hurt, or the
     injured leg's -1/-3; over HP/3 the good leg can't kick from standing, so the injured leg
     is used at -5, Will roll skipped), plus the torso penalty, instead of the arm penalty.
"""
import math
import gurps_grap as GG
from gurps_sim3 import C3
from gurps_sim2 import LIMB, EXTREMITY, FORT

PI_MODE = 'fixed'
_old = C3.update_partial_injury

def _adj(t, x):
    if t.HPT: return x // 2
    if t.LPT: return math.ceil(x * 1.5)
    return x

def update_partial_injury(s):
    if PI_MODE == 'off':
        s.pi_atk = s.pi_parry = s.pi_dodge = 0; s.arm_will = False
        s.pi_grab = s.pi_kick = s.pi_dx = 0
        return
    _old(s)                                     # sets pi_atk / pi_parry / pi_dodge / arm_will
    s.pi_grab = s.pi_atk; s.pi_kick = s.pi_atk; s.pi_dx = 0
    if PI_MODE == 'current':
        return
    t = s.t; now = C3.NOW; age = 2 * FORT(t); HP = t.HP
    human = getattr(t, 'human', False)
    arm = {}; leg = {}; torso = 0
    for rnd, loc, side, inj in s.wounds:
        if now - rnd < age: continue
        if loc == 'arm':
            if human: arm[side] = arm.get(side, 0) + inj
            else: leg['f' + side] = leg.get('f' + side, 0) + inj
        elif loc == 'leg': leg[side] = leg.get(side, 0) + inj
        elif loc not in LIMB | EXTREMITY: torso += inj
    def arm_pen(x):
        return 0 if x <= 0 else 1 if x <= HP / 5 else 3 if x <= HP / 3 else 5
    t_pen = 3 if torso > 2 * HP / 3 else 2 if torso > HP / 2 else 1 if torso > HP / 3 else 0
    a_strike = 0 if ('arm', 'a') in s.crippled else arm_pen(arm.get('a', 0))
    a_both = max([arm_pen(v) for k, v in arm.items() if ('arm', k) not in s.crippled] + [0])
    lg = max(leg.values(), default=0)
    d_pen = 2 if lg > HP / 3 else 1 if lg > HP / 5 else 0
    hl = max([v for k, v in leg.items() if not k.startswith('f')] + [0])
    k_pen = 0 if hl <= 0 else 1 if hl <= HP / 3 else 5
    s.pi_dx = _adj(t, t_pen)
    s.pi_atk = _adj(t, max(a_strike, t_pen)) if human else s.pi_dx
    s.pi_parry = s.pi_atk // 2
    s.pi_grab = _adj(t, max(a_both, t_pen)) if human else s.pi_dx
    s.pi_kick = _adj(t, max(k_pen, t_pen))
    s.pi_dodge = _adj(t, d_pen)
    s.arm_will = human and a_strike == 5
C3.update_partial_injury = update_partial_injury

# kicks: leg table instead of arm table
_base = C3.base_skill
def base_skill(s, tgt=None):
    b = _base(s, tgt)
    if PI_MODE == 'fixed' and getattr(s, 'mode', 'punch') in ('kick', 'stamp'):
        b += s.pi_atk - getattr(s, 'pi_kick', 0)
    return b
C3.base_skill = base_skill

# grabs: both arms
_gs = GG.grab_skill
def grab_skill(c, tgt):
    v = _gs(c, tgt)
    if PI_MODE == 'fixed':
        v += c.pi_atk - getattr(c, 'pi_grab', 0)
    return v
GG.grab_skill = grab_skill

# DX-based takedown option, both sides
def hold_side(target, ref, kind):
    gs = GG.grapplers(target)
    if not gs: return None
    best = max(gs, key=lambda g: GG.LST(g.t))
    extra = 4 * (len(gs) - 1)
    sm = GG.sm_bonus(best, target)
    if kind == 'takedown':
        dx = best.t.CO + 2 - (getattr(best, 'pi_grab', 0) if PI_MODE == 'fixed' else 0)
        return max(GG.LST(best.t) + 1, dx) + extra
    if kind == 'pin':
        return GG.LST(best.t) + 1 + extra + sm
    if kind == 'resist':
        return GG.LST(best.t) + (10 if target.pinned else 5) + extra
def target_side(target, kind, holder):
    t = target.t
    if kind == 'takedown':
        dx = t.CO - 4 - (getattr(target, 'pi_grab', 0) if PI_MODE == 'fixed' else 0)
        return max(GG.LST(t), dx)
    if kind == 'pin':
        return GG.LST(t) + GG.sm_bonus(target, holder)
    return GG.LST(t)
GG.hold_side = hold_side
GG.target_side = target_side
