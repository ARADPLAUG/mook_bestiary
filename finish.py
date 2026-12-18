"""Winning means incapacitating the animal or making it flee (GM, 2026-12-19).

He wins only when the animal is incapacitated (unconscious, dead, knocked out by its own
critical miss) or fails Cowardice (its "loses its nerve" critical miss counts too).  A pin or
a flip no longer ends the fight:

  * Pinned, an animal can only try to break free.  The pinner finishes it with whichever does
    more: a punch with his free hand (it can't defend), or strangling (B370): a Quick Contest of
    his Lifting ST against the higher of its Lifting ST or Fortitude; his margin is crushing
    damage to the neck, through its DR.
  * Flipped (Shell-Bound), a tortoise can't move or turn.  He attacks it from behind, so it can
    neither defend nor bite back; from there he can reach its hind legs, feet and shell.  Once a
    minute it rolls to right itself ("right" in its roster entry: that roll or less); on a
    success it's back on its feet.
"""
import itertools
import gurps_sim2 as G, gurps_sim3 as S, gurps_grap as GG, shell, quadruped as Q
import roster_final as F
from gurps_sim3 import C3

ENABLED = True
GG.OUT_ON_PIN = False
shell.OUT_ON_FLIP = False
BEHIND = ('torso', 'leg', 'foot')            # what he can reach behind a tortoise on its back

_D3 = {}
for a, b, c in itertools.product(range(1, 7), repeat=3):
    _D3[a + b + c] = _D3.get(a + b + c, 0) + 1 / 216
def _margin_dist(x, y):
    """P(margin m) for a Quick Contest of x against y, m > 0 only (x wins by m)."""
    out = {}
    for r1, p1 in _D3.items():
        for r2, p2 in _D3.items():
            m1, m2 = x - r1, y - r2
            if (m1 >= 0 or m2 < 0) and m1 > m2:        # he succeeds, or both fail and he's closer
                out[m1 - m2] = out.get(m1 - m2, 0) + p1 * p2
    return out

def _strangle_ev(c, T):
    dr = G.dr_at(T.t, 'neck')
    return sum(p * int(max(0, m - dr) * 1.5)
               for m, p in _margin_dist(GG.LST(c.t), max(GG.LST(T.t), S.FORT(T.t))).items())

def _strangle(c, T):
    m = GG.qc(GG.LST(c.t), max(GG.LST(T.t), S.FORT(T.t)))
    inj = int(max(0, m - G.dr_at(T.t, 'neck')) * 1.5)
    if inj > 0:
        T.take(inj, 'neck', inj > T.t.HP / 2)

# Location: a flipped tortoise can be hit only where he reaches from behind.
_tl = Q.target_locs
def target_locs(a, d):
    ls = _tl(a, d)
    if ENABLED and getattr(d, '_flipped', False):        # d is the template; finish mirrors the flag
        ls = tuple(l for l in ls if l in BEHIND) or ('torso',)
    return ls
Q.target_locs = target_locs

_dv = C3.defense_value
def defense_value(s, attacker, profile=None, telegraphic=False, mutate=False):
    if ENABLED and getattr(s, 'flipped', False):
        return (None, None)                      # attacked from behind
    return _dv(s, attacker, profile, telegraphic, mutate)
C3.defense_value = defense_value

_choose = S.choose_maneuver
def choose(c, tgt, threats):
    for x in GG.CUR:
        x.t._flipped = bool(getattr(x, 'flipped', False))
    if ENABLED:
        if getattr(c, 'flipped', False):
            c.flip_age = getattr(c, 'flip_age', 0) + 1
            if c.flip_age % 60 == 0 and G.r3d6() <= F.R.get(c.t.name, {}).get('right', 0):
                c.flipped = False; c.prone = False; c.flip_age = 0
            return ('noop', c), 'attack'
        if getattr(c, 'pinned', False):
            holder = max(GG.grapplers(c), key=lambda g: GG.LST(g.t), default=None)
            if holder is not None:
                return ('break', holder), 'attack'
        g = getattr(c, 'grappling', None)
        if getattr(c.t, 'human', False) and g is not None and g.pinned and c.busy_pin and not g.out:
            return ('finish', g), 'attack'
        if getattr(c.t, 'human', False) and getattr(tgt, 'flipped', False):
            if getattr(c, 'grappling', None) is tgt:        # he lets go and goes round behind it
                GG.release(tgt); c.grappling = None
            saved = GG.GRAB_BIAS; GG.GRAB_BIAS = -1e9      # nothing to grab for: strike it
            try:
                return _choose(c, tgt, threats)
            finally:
                GG.GRAB_BIAS = saved
    return _choose(c, tgt, threats)
S.choose_maneuver = choose

_act = S.act
def act(c, tgt, o):
    if isinstance(o, tuple) and o and o[0] == 'noop':
        return None
    if isinstance(o, tuple) and o and o[0] == 'finish':
        T = o[1]
        if T.out: return None
        punch = S.strike_ev(c.t, T.t, c.base_skill(T), None)[2]
        if _strangle_ev(c, T) > punch:
            return _strangle(c, T)
        return _act(c, T, 'attack')
    return _act(c, tgt, o)
S.act = act
