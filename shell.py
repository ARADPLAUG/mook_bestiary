"""Shell-Bound (GM, 2026-12-15): a tortoise taken down lands on its back.

On its back it can't Change Posture; once a minute it rolls to right itself (the roll is in its
stat block).  A minute is longer than any fight here, so in the simulation a takedown on a
shell-bound animal puts it out of the fight, as a pin does.  Mark an animal with
"shell_bound": true in its roster entry.


FLIP = 'takedown': a successful takedown contest puts it on its back (the calibrated model).
FLIP = 'knockover' (B353 for an object, once it's grappled): with the tortoise held, an Attack
turns it over with no roll if it weighs up to 12 x the attacker's Basic Lift ("weight" in its
roster entry, lb); heavier, a takedown only puts it prone, and it gets up as usual.
FLIP = 'lift' (B353-354): turning it over is lifting an unwilling creature: grapple it first, then
a Two-Handed Lift of up to 8 x Basic Lift, which takes four seconds; it may break free meanwhile,
and a new grab starts the count again.  Heavier, a takedown only puts it prone.
"""
import gurps_sim3 as S, roster_final as F
ENABLED = True
OUT_ON_FLIP = True        # finish.py turns this off: a flipped tortoise isn't incapacitated
FLIP = 'lift'                                     # GM, 2026-12-16
def basic_lift(t):
    st = getattr(t, 'LST', None) or t.ST
    return st * st / 5.0
_act = S.act
def act(c, tgt, o):
    T = o[1] if isinstance(o, tuple) and len(o) > 1 and o[0] == 'takedown' else None
    sb = ENABLED and T is not None and F.R.get(T.t.name, {}).get('shell_bound')
    if ENABLED and FLIP == 'lift' and isinstance(o, tuple) and o and o[0] == 'grab':
        G = o[1]
        held = c in getattr(G, 'grappled_by', ())
        r = _act(c, tgt, o)
        if not held and c in getattr(G, 'grappled_by', ()):
            G.lift = 0                            # a new hold: the lift starts over
        return r
    if sb and FLIP == 'lift':
        w = F.R[T.t.name].get('weight')
        if w is not None and w <= 8 * basic_lift(c.t):
            if not T.out and c in T.grappled_by:
                T.lift = getattr(T, 'lift', 0) + 1
                if T.lift >= 4:
                    T.prone = True; T.out = OUT_ON_FLIP; T.flipped = True
            return None
        return _act(c, tgt, o)
    if sb and FLIP == 'knockover':
        w = F.R[T.t.name].get('weight')
        if w is not None and w <= 12 * basic_lift(c.t):
            if not T.out:
                T.prone = True; T.out = OUT_ON_FLIP; T.flipped = True
            return None
        return _act(c, tgt, o)                    # too heavy: a takedown only, it can get up
    was = T.prone if T is not None else None
    r = _act(c, tgt, o)
    if sb and not was and T.prone:
        T.out = OUT_ON_FLIP; T.flipped = True
    return r
S.act = act
