"""Flanking (GM, 2026-11-25).  No hex map; positions follow from how many foes are on one target.

A defender has 3 front hexes, 2 side hexes and 1 rear hex.  Flanking foes spread round it and it turns
to keep the most in front with an empty hex at its back (GM, 2026-11-25, corrected):
  - 2 foes stand opposite each other: one in front, one at its side (-2 to defend against it);
  - 3 to 5 foes: two at its sides;
  - 6 or more: all six hexes taken, so two at its sides and the rest behind it (no active defense),
    and no retreat.
Turning to put another foe in front costs the defender its step, and the foes simply step round
again, so the picture holds each second.  Only foes with CH 3+ work round to a flank; a foe below CH 3
attacks from in front.  Which foes take the side and rear places: the ones that came in last.
"""
import gurps_grap as GG
from gurps_sim3 import C3

FLANKING = True
ON_TARGET = False     # True: count only foes whose target is this defender (needed for group-vs-group)

def position(s, attacker):
    """Front, side or rear, from how many foes are on s.  Foes with CH 3+ spread round it:
    two stand opposite (one in front, one at its side), three or more put two at its sides,
    and only with all six hexes taken (6+ foes) does anyone get behind it."""
    if not FLANKING or getattr(attacker.t, 'CH', 0) < 3:
        return 'front', 0
    foes = [c for c in GG.CUR if c.side != s.side and not c.out
            and (not ON_TARGET or getattr(c, 'target', None) is s or c is attacker)]
    if attacker not in foes:
        return 'front', len(foes)
    k = len(foes)
    if k >= 6:
        i = foes.index(attacker)
        return ('front' if i < 3 else 'side' if i < 5 else 'rear'), k
    flankers = [f for f in foes if getattr(f.t, 'CH', 0) >= 3]
    nside = min(k - 1, 2)
    if nside and attacker in flankers[-nside:]:
        return 'side', k
    return 'front', k

_dv = C3.defense_value
def defense_value(s, attacker, profile=None, telegraphic=False, mutate=False):
    pos, n = position(s, attacker)
    if pos == 'rear':
        return (None, None)
    surrounded = FLANKING and n >= 6
    saved = s.retreated
    if surrounded: s.retreated = True                 # no hex left to retreat into
    kind, val = _dv(s, attacker, profile, telegraphic, mutate)
    if surrounded: s.retreated = saved
    if kind is not None and pos == 'side':
        val -= 2
    return kind, val
C3.defense_value = defense_value
