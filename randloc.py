"""Random hit locations for everyone (GM, 2026-12-26).

No one aims: every attack is made at no location penalty, and a hit rolls 3d on the target's
body table (Basic Set pp. B398-400, B552-553; claude/Hit_Locations.md):

  humanoid    3-4 skull, 5 face, 6-7 leg, 8 arm, 9-11 torso, 12 arm, 13-14 leg, 15 hand,
              16 foot, 17-18 neck; on 11 (abdomen) roll 1d, a 1 is the groin (GM)
  quadruped   3-4 skull, 5 face, 6 neck, 7-8 foreleg, 9-11 torso, 12 groin, 13-14 hind leg,
              15-16 foot, 17-18 tail (torso if the tail is very short)
  avian       as quadruped, with wings for forelegs and a tail at 17-18
  vermiform   3-4 skull, 5 face, 6-8 neck, 9-18 torso

Any torso hit by a crushing, impaling or piercing attack: roll 1d, a 1 is the vitals
(Martial Arts).  Crushing on the vitals is x1, with knockdown at -5 (Martial Arts).  A face
hit from the front by an impaling or piercing attack: roll 1d, a 1 is the skull.
A trample on a foe 3+ SM smaller has no hit location (B404): it lands on the torso.
Not modelled: joints and arteries on limb, hand, foot and neck hits; the nose.
"""
import random
import gurps_sim2 as G, gurps_sim3 as S, quadruped as Q

ENABLED = True

def d6():
    return random.randint(1, 6)

def roll_loc(dt, dtype):
    r = G.r3d6(); b = Q.body(dt)
    if b == 'vermiform':
        loc = 'skull' if r <= 4 else 'face' if r == 5 else 'neck' if r <= 8 else 'torso'
    elif b in ('quadruped', 'avian'):
        loc = {3: 'skull', 4: 'skull', 5: 'face', 6: 'neck', 7: 'arm', 8: 'arm', 9: 'torso',
               10: 'torso', 11: 'torso', 12: 'groin', 13: 'leg', 14: 'leg', 15: 'foot',
               16: 'foot'}.get(r, 'tail' if Q.has_tail(dt) else 'torso')
    else:
        loc = {3: 'skull', 4: 'skull', 5: 'face', 6: 'leg', 7: 'leg', 8: 'arm', 9: 'torso',
               10: 'torso', 11: 'torso', 12: 'arm', 13: 'leg', 14: 'leg', 15: 'hand',
               16: 'foot'}.get(r, 'neck')
        if r == 11 and d6() == 1:
            loc = 'groin'
    if loc == 'torso' and dtype in ('cr', 'imp', 'pi') and d6() == 1:
        loc = 'vitals'
    if loc == 'face' and dtype in ('imp', 'pi') and d6() == 1:
        loc = 'skull'
    return loc

# Attacks: no aimed locations, so every attack is judged as a torso attack (penalty 0).
_tl = Q.target_locs
def target_locs(a, d):
    return ('torso',) if ENABLED else _tl(a, d)
Q.target_locs = target_locs

_rh = S.resolve_hit
def resolve_hit(c, tgt, loc, crit):
    if ENABLED and loc == 'torso':
        t = c.t
        if not (getattr(t, 'trample', False) and getattr(t, 'SM', 0) - getattr(tgt.t, 'SM', 0) >= 3):
            loc = roll_loc(tgt.t, t.dtype)
    return _rh(c, tgt, loc, crit)
S.resolve_hit = resolve_hit

_wm = G.wound_mult
def wound_mult(loc, dtype):
    if loc == 'vitals' and dtype == 'cr':
        return 1.0                                   # Martial Arts: crushing on the vitals
    return _wm(loc, dtype)
G.wound_mult = wound_mult
