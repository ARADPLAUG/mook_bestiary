"""House rule (2026-11-06): Feverish Defense (B357) on every active defence.

Every combatant, PC or animal, spends 1 FP for +2 on each active defence roll, as long
as spending it leaves them at or above 1/3 of max FP.  Replaces gurps_sim3's
conditional version (IN 4+ only, defence 13 or less, only against a dangerous blow).
Mighty Blows and Flurry of Blows (IN 4+) still draw on the same FP pool.
"""
import gurps_grap as GG                    # patches C3.defense_value first
from gurps_sim3 import C3, crit_fail, succ, r3d6


def fp_left_ok(s, cost=1):
    return s.fp - cost >= s.t.FP / 3


def defend(s, da, attacker, telegraphic=False, threat=0.0):
    kind, val = s.defense_value(attacker, telegraphic=telegraphic, mutate=True)
    if kind is None:
        return False
    if s.eval_target == attacker.name:                  # Evaluate counters Deceptive
        da = max(0, da - s.eval_bonus)
    val -= da
    if fp_left_ok(s):
        s.fp -= 1; val += 2                             # Feverish Defense
    if val < 3: return False   # no roll below effective skill 3 (House Rulings)
    roll = r3d6()
    if crit_fail(roll, val):
        return 'crit'                                   # house rule
    return succ(roll, val)


C3.defend = defend



def feverish_grab(T):
    if fp_left_ok(T):
        T.fp -= 1
        return 2
    return 0


GG.FEVERISH = feverish_grab


# Estimates: a defence value asked for without rolling (mutate=False) can include the +2
# whenever the defender can still pay.  Whether that helps the PCs depends on the matchup
# (it costs them against the gazelle fawn, helps against the grazers), so it is a switch:
# ESTIMATE_FEVERISH = True/False, and the tiers use whichever serves the PCs better.
ESTIMATE_FEVERISH = False
_dv = C3.defense_value
def defense_value(s, attacker, profile=None, telegraphic=False, mutate=False):
    kind, val = _dv(s, attacker, profile, telegraphic, mutate)
    if ESTIMATE_FEVERISH and kind is not None and not mutate and fp_left_ok(s):
        val += 2
    return kind, val
C3.defense_value = defense_value
