"""IN-based tactics, revised (GM, 2026-11-26).

IN 3 animals make a Committed Attack (Determined, +2) when their effective attack skill is
COMMIT_SKILL (6) or less, where a critical failure becomes more likely (GM, 2026-11-26; this replaced
a first version that committed when the blow's chance to land was under 40%).  The original trigger
(the foe would probably defend, >60%) never fired against the Cripple, whose Dodge rarely succeeds.  Everything else in the IN table is unchanged:
  IN 0-1 plain attacks; IN 2+ All-Out (Determined) on a helpless foe (frozen, stunned or down);
  IN 3 also All-Out Defense below 1/3 HP; IN 4+ choose by expected harm (All-Out against a foe
  still fighting); IN 5+ feints, Evaluate and Telegraphic Attack.
"""
import gurps_sim3 as S3, gurps_grap as GG
from gurps_sim3 import p_success
COMMIT_SKILL = 6
ENABLED = True
_old = S3.choose_maneuver
def choose_maneuver(c, tgt, threats):
    t = c.t; pol = S3.policy(t)
    if not ENABLED or pol['chooser'] != 'reflex' or 'committed_det' not in pol['menu']:
        return _old(c, tgt, threats)
    if GG.grapplers(c):                    # held: bite from the hold or break free (gurps_grap), as before
        return _old(c, tgt, threats)       # (fix 2026-12-15: this check was missing, so held IN 3 animals fought on)
    helpless = tgt.stunned or tgt.mstun or tgt.prone
    if 'aod_hurt' in pol['menu'] and c.hp < t.HP / 3 and threats and c.passive_run < 2:
        return 'aod', 'aod'
    if 'aoa_det_helpless' in pol['menu'] and helpless:
        return 'aoa_det', 'aoa'
    if c.base_skill(tgt) <= COMMIT_SKILL:
        return 'committed_det', 'committed'
    return 'attack', 'attack'
S3.choose_maneuver = choose_maneuver


# Proposal (not adopted): an IN 3 animal adds Mighty Blows to its Committed Attacks, when the FP
# allows and the extra damage is worth it, as IN 4+ fighters do.  Off unless switched on.
MIGHTY_COMMITTED = False
MIGHTY_ALL_LOW_IN = False      # test only: IN 0-3 use Mighty Blows on any attack but All-Out, when worth it
_fp_ok = S3.C3.fp_ok
def fp_ok(s, cost=1):
    if getattr(s, '_press', False):
        return s.fp - cost >= s.t.FP / 3
    return _fp_ok(s, cost)
S3.C3.fp_ok = fp_ok
_act = S3.act
def act(c, tgt, o):
    name = S3.policy(c.t)['name']
    press = ((MIGHTY_COMMITTED and o == 'committed_det' and name == 'environmental')
             or (MIGHTY_ALL_LOW_IN and isinstance(o, str) and not o.startswith('aoa')
                 and name in ('mindless', 'hardcoded', 'associative', 'environmental')))
    if press: c._press = True
    try:
        return _act(c, tgt, o)
    finally:
        if press: c._press = False
S3.act = act
