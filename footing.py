"""Bad footing on loose sand (B547 combat modifiers): -2 to every attack roll (strikes and grabs)
and -1 to every active defence, for anyone not adapted.  Animals with Terrain Adaptation (Sand)
or Sure-Footed (Sand) ignore it (t.sand = True).  The reference PC is not adapted."""
import gurps_sim2 as G
import fp_rule  # noqa: wrap after the Feverish Defense wrapper
from gurps_sim3 import C3
FOOTING = True
ATK, DEF = 2, 1
SAND_TA = {'Camel calf (newborn)', 'Camel calf', 'Camel bull (in rut)', 'Sand gazelle (doe)', 'Sand gazelle (buck)',
           'Oryx calf', 'Oryx (yearling)', 'Oryx bull', 'Ostrich chick', 'Ostrich (yearling)', 'Ostrich (big male)',
           'Houbara bustard', 'Dabb lizard', 'Desert monitor (young)'}
SAND_SF = {'Jackal (young)', 'Jackal (big male)', 'Desert wolf (young)', 'Erg lioness'}
ADAPTED = SAND_TA | SAND_SF
def bad(c): return FOOTING and not getattr(c.t, 'sand', False)
_asm = G.C.attack_skill_mod
def attack_skill_mod(s):
    return _asm(s) - (ATK if bad(s) else 0)
G.C.attack_skill_mod = attack_skill_mod
_dv = C3.defense_value
def defense_value(s, attacker, profile=None, telegraphic=False, mutate=False):
    kind, val = _dv(s, attacker, profile, telegraphic, mutate)
    if kind is not None and bad(s): val -= DEF
    return kind, val
C3.defense_value = defense_value
