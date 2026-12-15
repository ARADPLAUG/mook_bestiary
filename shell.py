"""Shell-Bound (GM, 2026-12-15): a tortoise taken down lands on its back.

On its back it can't Change Posture; once a minute it rolls to right itself (the roll is in its
stat block).  A minute is longer than any fight here, so in the simulation a takedown on a
shell-bound animal puts it out of the fight, as a pin does.  Mark an animal with
"shell_bound": true in its roster entry.
"""
import gurps_sim3 as S, roster_final as F
ENABLED = True
_act = S.act
def act(c, tgt, o):
    T = o[1] if isinstance(o, tuple) and len(o) > 1 and o[0] == 'takedown' else None
    was = T.prone if T is not None else None
    r = _act(c, tgt, o)
    if (ENABLED and T is not None and not was and T.prone
            and F.R.get(T.t.name, {}).get('shell_bound')):
        T.out = True; T.flipped = True
    return r
S.act = act
