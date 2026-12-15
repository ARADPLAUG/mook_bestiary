"""Quadruped hit locations (Basic Set p. B552; GM, 2026-12-15).

An animal whose roster entry has "body": "quadruped" is hit on the quadruped table, not the
human one.  The internal names stay the simulator's: 'arm' is a foreleg, 'leg' a hind leg,
'foot' a foot; it has no 'hand'.  An animal with "tail": true also has a tail (-3); with a very
short tail (a hare's, a tortoise's) a tail roll is a torso hit, so it has no tail location.

  * Legs (Extra Legs, four legs, B54): losing one leg (a crippled leg or foot) leaves it
    standing at half Move; losing a second makes it fall.  The fights here are at contact,
    so the first leg changes nothing; the second puts it down for good.
  * Tail (B553): crippled as an extremity (injury over HP/3, excess lost).  A crippled tail
    costs a ground animal -1 DX: -1 to its attack skill (CO-based).
  * Partial Injuries already count an animal's 'arm' as a foreleg (realistic_fix).
"""
import random
import gurps_sim2 as G, gurps_sim3 as S, roster_final as F
from gurps_sim3 import PEN, EXTREMITY, C3, can_deceive, p_success, p_crit_at, p_crit_fail, e_inj

ENABLED = True
PEN['tail'] = -3
EXTREMITY.add('tail')


def body(t):
    return F.R.get(getattr(t, 'name', None), {}).get('body', 'humanoid')


def has_tail(t):
    return bool(F.R.get(getattr(t, 'name', None), {}).get('tail'))


def target_locs(a, d):
    ls = S.locs_for(a)
    if not ENABLED or body(d) != 'quadruped':
        return ls
    out = [l for l in ls if l != 'hand']
    if (has_tail(d) and S.policy(a)['aim'] == 'any'
            and S.max_loc_penalty(a.PR) <= PEN['tail']):
        out.append('tail')
    return tuple(out) or ('torso',)


_SE = {}
def strike_ev(a, d, base, dfn0, dmg_add=0, telegraphic=False, n=1):
    """gurps_sim3.strike_ev, with the target's own hit locations."""
    key = (id(a), id(d), base, dfn0, dmg_add, telegraphic, ENABLED)
    hit = _SE.get(key)
    if hit is None:
        allow_da = can_deceive(a) and not telegraphic
        best = ('torso', 0, 0.0)
        for loc in target_locs(a, d):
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
S.strike_ev = strike_ev


# One tail, not a left and a right one: keep both sides' accumulated injury in step.
_take = C3.take
def take(s, inj, loc, major=False, double_shock=False):
    if loc != 'tail':
        return _take(s, inj, loc, major, double_shock)
    ka, kb = ('tail', 'a'), ('tail', 'b')
    acc = max(s.acc.get(ka, 0), s.acc.get(kb, 0)); s.acc[ka] = s.acc[kb] = acc
    if ka in s.crippled or kb in s.crippled:
        s.crippled.update((ka, kb))
    r = _take(s, inj, loc, major, double_shock)
    acc = max(s.acc.get(ka, 0), s.acc.get(kb, 0)); s.acc[ka] = s.acc[kb] = acc
    if ka in s.crippled or kb in s.crippled:
        s.crippled.update((ka, kb))
    return r
C3.take = take


_cs = C3.cripple_side
def cripple_side(s, loc, side):
    if not ENABLED or body(s.t) != 'quadruped':
        return _cs(s, loc, side)
    if loc == 'tail':
        s.tail_crippled = True
        return
    limb = {'arm': 'fore', 'hand': 'fore', 'leg': 'hind'}.get(loc) or random.choice(('fore', 'hind'))
    lost = getattr(s, 'legs_lost', None)
    if lost is None:
        lost = s.legs_lost = set()
    lost.add((limb, side))
    if len(lost) >= 2:
        s.leg = True; s.prone = True                # a second leg gone: it falls
C3.cripple_side = cripple_side


_bs = C3.base_skill
def base_skill(s, tgt=None):
    return _bs(s, tgt) - (1 if getattr(s, 'tail_crippled', False) else 0)
C3.base_skill = base_skill
