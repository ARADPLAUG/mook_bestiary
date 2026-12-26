"""Size in melee (Pyramid #3/77, "Combat Writ Large": Size Modifiers in Melee Combat; Grappling).
TEST ONLY until the GM adopts it: off by default.

Strikes: the larger fighter takes the SM difference as a penalty; the smaller one adds it as a
bonus, to a maximum of +4.  Grapples: the larger fighter gets +1 per point of SM difference
(maximum +4) instead; a smaller grappler gets the same bonus as for strikes.
"""
import gurps_sim3 as S, gurps_grap as GG
from gurps_sim3 import C3

ENABLED = False

def rel(att_t, tgt_t, grapple=False):
    d = getattr(tgt_t, 'SM', 0) - getattr(att_t, 'SM', 0)   # >0: the target is bigger
    if d >= 0:
        return min(4, d)
    return min(4, -d) if grapple else d

_bs = C3.base_skill
def base_skill(s, tgt=None):
    b = _bs(s, tgt)
    if ENABLED and tgt is not None:
        b += rel(s.t, tgt.t) - getattr(tgt.t, 'SM', 0)
    return b
C3.base_skill = base_skill

_gs = GG.grab_skill
def grab_skill(c, tgt):
    b = _gs(c, tgt)
    if ENABLED:
        b += rel(c.t, tgt.t, grapple=True) - getattr(tgt.t, 'SM', 0)
    return b
GG.grab_skill = grab_skill
