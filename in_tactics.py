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



# Extra effort below IN 4 (GM, 2026-12-16).  Never if it would leave the animal under 1/3 of its FP.
#   IN 2: on a helpless foe, its All-Out Attack (Determined) carries Mighty Blows (GM, 2026-12-28; before, Flurry).
#   IN 3: the same, or Flurry of Blows when that single blow's effective skill is FLURRY_AT or more;
#         and its Committed Attacks carry Mighty Blows.
EE_LOW_IN = True
FLURRY_WITH_AOA = True         # the reading used: Flurry on the All-Out Attack, at +4 and the halved -3
def _fp_room(c, cost):
    return c.fp - cost >= c.t.FP / 3
def _rs(t):
    return (3 if t.wm else 6) // 2                     # the Rapid Strike penalty, halved by Flurry
HELPLESS_EE = 'mighty'         # GM, 2026-12-28: Mighty Blows on the All-Out; IN 3 uses Flurry at FLURRY_AT or more.
                               # ('flurry' = the 2026-12-16 ruling; 'best' = whichever is expected to hurt more)
FLURRY_AT = 17                 # effective skill of the single All-Out blow
def _mighty_better(c, tgt, bonus):
    """expected injury to a foe that can't defend: one blow at +2 damage against two at the halved penalty."""
    import gurps_sim2 as G
    p = lambda s: p_success(s) if s >= 3 else 0.0
    sk = c.base_skill(tgt) + bonus
    return p(sk) * S3.e_inj(c.t, tgt.t, 'torso', 2) >= 2 * p(sk - _rs(c.t)) * S3.e_inj(c.t, tgt.t, 'torso', 0)
_choose = S3.choose_maneuver
def choose_low_in(c, tgt, threats):
    t = c.t; name = S3.policy(t)['name']
    if (EE_LOW_IN and name in ('associative', 'environmental') and not GG.grapplers(c)
            and (tgt.stunned or tgt.mstun or tgt.prone)
            and not ('aod_hurt' in S3.policy(t)['menu'] and c.hp < t.HP / 3 and threats and c.passive_run < 2)
            and _fp_room(c, 1)):
        bonus = 4 if FLURRY_WITH_AOA else 0
        if (HELPLESS_EE == 'mighty' and (name == 'associative' or c.base_skill(tgt) + 4 < FLURRY_AT)) or (HELPLESS_EE == 'best' and _mighty_better(c, tgt, bonus)):
            return 'aoa_mighty', 'aoa'
        if _fp_room(c, 2) and (name == 'associative' or c.base_skill(tgt) + bonus - _rs(t) >= 6):
            return ('aoa_rapid', 'aoa') if FLURRY_WITH_AOA else ('rapid', 'attack')
    return _choose(c, tgt, threats)
S3.choose_maneuver = choose_low_in
_fp_ok = S3.C3.fp_ok
def fp_ok(s, cost=1):
    if getattr(s, '_press', False):
        return _fp_room(s, cost)
    return _fp_ok(s, cost)
S3.C3.fp_ok = fp_ok
_act = S3.act
def act(c, tgt, o):
    name = S3.policy(c.t)['name']
    press = EE_LOW_IN and name in ('associative', 'environmental') and o in ('aoa_rapid', 'rapid')
    always = EE_LOW_IN and name == 'environmental' and o == 'committed_det' and _fp_room(c, 1)
    c._press = press or always; c._mighty_always = always
    try:
        return _act(c, tgt, o)
    finally:
        c._press = False; c._mighty_always = False
S3.act = act
