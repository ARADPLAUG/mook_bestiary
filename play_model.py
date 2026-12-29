"""Play-condition model (2026-11-25): one Cripple against realistic groups, plus k-PC runs for the
encounter budget.  Rules on top of the published calibration: crushing minimum 1 (before DR), no cap on
attackers, flanking counted against the foes actually on each defender."""
import json, random, zlib
import sand_final
import gurps_sim2 as G, gurps_sim3 as S3, gurps_grap as GG, roster_final as F
import realistic_fix as RF, flanking as FL, footing, fp_rule
import in_tactics   # IN 3 commits at attack skill 6 or less (GM, 2026-11-26)
import shell        # Shell-Bound: a tortoise taken down is out of the fight (GM, 2026-12-15)
import quadruped    # quadrupeds hit on the quadruped table (GM, 2026-12-15)
import finish       # he wins only when the animal is incapacitated or flees (GM, 2026-12-19)
import randloc      # everyone hits random locations (GM, 2026-12-26)
import sizemelee    # Pyramid 3/77 size in melee and grappling (GM, 2026-12-26)
import techgrap     # Martial Arts: Technical Grappling (GM, 2026-12-29)
MAX_ROUNDS = 600
G.CR_MIN = 1; S3.CAP = None; FL.FLANKING = True; FL.ON_TARGET = True; RF.PI_MODE = 'fixed'; footing.FOOTING = True
FOOTING_ON = True   # bad footing on loose sand; a level without it sets this False
R = json.load(open('sand_final5.json'))
KEYS = ('ST', 'SST', 'LST', 'HT', 'ATH', 'FORT', 'FP', 'HP', 'dmg', 'CO', 'speed', 'dodge', 'skill')
seed = lambda *a: zlib.crc32(repr(a).encode()) % 10**6
def tmpl(n):
    o = R[n]; t = F.mk(n, **{k: o[k] for k in KEYS}); t.sand = n in footing.ADAPTED; t.notice = o.get('notice'); t.cant_stand = bool(o.get('cant_stand')); return t
_kd = S3.C3.knockdown_roll
def knockdown_roll(s, loc, major):
    _kd(s, loc, major)
    if s.prone or s.out: s.was_down = True
S3.C3.knockdown_roll = knockdown_roll
def setup(names):
    G.CR_MIN = 1; S3.CAP = None; FL.FLANKING = True; FL.ON_TARGET = True; RF.PI_MODE = 'fixed'; footing.FOOTING = FOOTING_ON
    fp_rule.ESTIMATE_FEVERISH = any(R[n].get('estimate') for n in names)
def play(names, k=1, n=300, tag=''):
    """k reference PCs (the Cripple's stats) against the group `names`."""
    setup(names); random.seed(seed(tuple(names), k, tag))
    amb = 'B' if any(x in F.SURPRISERS for x in names) else None
    out = dict(win=0, death=0, down=0, inj=0.0, fled=0, rounds=0.0, surprised=0)
    for _ in range(n):
        r = GG.fight([GG.pc6('bare') for _ in range(k)], [tmpl(x) for x in names], ambush=amb, max_rounds=MAX_ROUNDS)
        pcs = [c for c in GG.CUR if c.side == 0]; an = [c for c in GG.CUR if c.side == 1]
        out['win'] += r['winner'] == 0; out['death'] += any(c.dead for c in pcs)
        out['down'] += any(getattr(c, 'was_down', False) for c in pcs)
        out['inj'] += sum(c.t.HP - max(c.hp, -c.t.HP * 5) for c in pcs) / k
        out['fled'] += sum(c.fled for c in an) / len(an); out['rounds'] += r['rounds']; out['surprised'] += bool(r['surprised'])
    return {key: round(v / n, 3) for key, v in out.items()}
