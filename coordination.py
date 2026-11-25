"""Coordination by CH (proposal, 2026-11-25), following the GM's CH table.

CH 0-1  no coordination.  CH 1 also treats its own kind as rivals: only one animal of a species
        engages a given foe at a time; the others hang back (threat display) until it is out of the
        fight.  Different species ignore each other.
CH 2    tolerates others nearby: attacks alongside them, but each comes at him from wherever it is
        (no flanking), and one fleeing doesn't affect the rest.
CH 3    flocking: works round to flank (flanking.py), and panic spreads: when any ally flees, each
        CH 3 ally with Cowardice rolls against it at once.
CH 4    pack bonds: flanks; focuses the most hurt foe (gurps_sim3.coordinates); holds together (no
        panic contagion, and it won't flee while a packmate of its species is grappled or pinned);
        protects the group: while the foe holds a packmate, it attacks him All-Out (Determined).
CH 5    all of CH 4, plus tactical deception: the first of the pack to act on a foe each second feints
        instead of attacking, and its margin counts against his defense for every packmate's attack
        that second (an exception to "allies can't use his Feint").
"""
import re
import gurps_grap as GG, gurps_sim3 as S3, gurps_sim2 as G
from gurps_sim3 import C3, roll_contest
from gurps_sim import r3d6

COORD = True
SPECIES = {'Oryx calf': 'Oryx', 'Oryx': 'Oryx', 'Camel calf': 'Camel', 'Camel bull': 'Camel',
           'Gazelle fawn': 'Sand gazelle', 'Sand gazelle': 'Sand gazelle', 'Donkey foal': 'Donkey',
           'Feral donkey foal': 'Donkey', 'Feral donkey': 'Donkey', 'Goat kid': 'Goat', 'Lamb': 'Sheep',
           "Ram": 'Sheep', 'Ostrich chick': 'Ostrich', 'Ostrich': 'Ostrich'}
def species(c):
    base = re.sub(r'\s*\(.*\)$', '', c.t.name)
    return SPECIES.get(base, base)
ch = lambda c: getattr(c.t, 'CH', 0) or 0
def allies(c):
    return [a for a in GG.CUR if a.side == c.side and a is not c and not a.out]
def pack(c):
    return [a for a in allies(c) if species(a) == species(c) and ch(a) >= 4]
def held(a):
    return bool(GG.grapplers(a)) or getattr(a, 'pinned', False)

# ---- CH 1: rivals take turns ------------------------------------------------------------
_choose_target = S3.choose_target
def choose_target(c, cand, side_focus):
    tgt = _choose_target(c, cand, side_focus)
    c.hold = False
    if COORD and c.side == 1 and ch(c) <= 1 and not GG.grapplers(c):
        rivals = [a for a in allies(c) if species(a) == species(c) and ch(a) <= 1
                  and getattr(a, 'on', None) is tgt]
        if rivals:
            c.hold = True
            return tgt
    c.on = tgt
    return tgt
S3.choose_target = choose_target

# ---- CH 4 protect, CH 5 team feint ---------------------------------------------------------
_choose = S3.choose_maneuver
def choose_maneuver(c, tgt, threats):
    if COORD and c.side == 1 and not getattr(c.t, 'human', False) and not GG.grapplers(c):
        if ch(c) >= 4 and any(held(a) and (getattr(tgt, 'grappling', None) is a or tgt in GG.grapplers(a))
                              for a in pack(c)):
            return 'aoa_det', 'aoa'
        if ch(c) >= 5:
            mates = [a for a in pack(c) if ch(a) >= 5 and getattr(a, 'target', None) is tgt]
            if mates and getattr(tgt, 'team_feint_round', None) != C3.NOW:
                tgt.team_feint_round = C3.NOW
                return 'team_feint', 'attack'
    return _choose(c, tgt, threats)
S3.choose_maneuver = choose_maneuver

_act = S3.act
def act(c, tgt, o):
    if COORD and getattr(c, 'hold', False):
        c.hold = False
        return                                            # CH 1 rival hangs back this second
    if o == 'team_feint':
        pen = roll_contest(c.base_skill(tgt), tgt.t.skill)
        if pen:
            for a in pack(c):
                tgt.feinted[a.name] = [pen, C3.NOW]
        return
    return _act(c, tgt, o)
S3.act = act

# ---- CH 3 panic, CH 4 holding together ------------------------------------------------------
_morale = G.C.morale
def morale(s, trigger):
    if COORD and ch(s) >= 4 and any(held(a) for a in pack(s)):
        return                                            # won't run while a packmate is held
    was = s.fled or s.wants_flee
    _morale(s, trigger)
    if COORD and not was and (s.fled or s.wants_flee):
        spread_panic(s)
def spread_panic(fleer):
    for a in [x for x in GG.CUR if x.side == fleer.side and x is not fleer and not x.out]:
        if ch(a) != 3 or not a.t.cowardice or a.fled or a.wants_flee:
            continue
        if r3d6() > a.t.cowardice:
            if GG.grapplers(a): a.wants_flee = True
            else: a.out = True; a.fled = True
            spread_panic(a)
G.C.morale = morale
