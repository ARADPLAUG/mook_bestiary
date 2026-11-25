"""
CER v3: the vector rating refitted against simulator v2 (hit locations, critical
tables, Basic Set surprise).  Same design as v2 (vector per creature, fixed
reference party, fitted logistic link), with the injury model upgraded to use the
attacker's own location/Deceptive choice, and an optional critical-table term.
"""
import math, random, statistics, json, sys, time
import gurps_sim2 as S
from gurps_sim2 import (T2, upgrade, choose_attack, land_prob, best_single_defense,
                        expected_injury_at, dr_at, wound_mult, injury_cap, dice_dist,
                        PEN, HEAD, LIMB, EXTREMITY, MULT)
from gurps_sim import _dist
from cer_v2 import fit_logistic, apply_logistic, metrics
from real_cer import cer
from hotms import hotms

REF_PARTY = [S.KNIGHT2, S.SWASH2, S.BARB2]      # PLACEHOLDER reference party
ENGAGE_CAP = 3

# ---------------------------------------------------------------- per-attack expectation
def crit_bonus(a, d, loc):
    """Expected extra injury from the Critical Hit Table relative to a normal hit
    at loc (doubling/tripling/max damage and halved DR).  Body table only; head
    crits use the body approximation.  [SIMPLIFIED]"""
    dr = dr_at(d, loc); mult = wound_mult(loc, a.dtype); cap = injury_cap(loc, d.HP)
    def inj(raw, dr_):
        raw = max(raw, 0 if a.dtype == 'cr' else 1)
        pen = raw - dr_
        if pen <= 0: return 0
        v = max(1, int(pen * mult))
        return min(v, cap) if cap else v
    dd = dice_dist(a.dice)
    normal = sum(p * inj(s + a.add, dr) for s, p in dd.items())
    e = {'x3': sum(p * inj(3 * (s + a.add), dr) for s, p in dd.items()),
         'x2': sum(p * inj(2 * (s + a.add), dr) for s, p in dd.items()),
         'max': inj(6 * a.dice + a.add, dr),
         'half': sum(p * inj(s + a.add, dr // 2) for s, p in dd.items())}
    table = {3: 'x3', 18: 'x3', 5: 'x2', 16: 'x2', 6: 'max', 15: 'max', 4: 'half', 17: 'half'}
    exp = sum(_dist[r] / 216 * e[table[r]] for r in table) + \
          sum(_dist[r] / 216 * normal for r in range(3, 19) if r not in table)
    return exp - normal

def ev_attack(a, d, m=1, crits=False, fumbles=True):
    """Expected injury per second a->d, a using its own tactics, d facing m attackers.
    fumbles: discount by the chance a critical miss costs the next turn."""
    loc, da, ev = choose_attack(a, d, m=m)
    if fumbles:
        from gurps_sim2 import p_crit_fail
        net0 = a.skill - (a.atk_pen if a.attacks > 1 else 0) + PEN[loc] - 2 * da
        ev *= (1 - p_crit_fail(net0))
    if crits:
        base = a.skill - (a.atk_pen if a.attacks > 1 else 0)
        net = base + PEN[loc] - 2 * da
        ct = 4 + (1 if net >= 15 else 0) + (1 if net >= 16 else 0)
        p_crit = sum(_dist[3:ct + 1]) / 216
        ev += p_crit * crit_bonus(a, d, loc)
    return a.attacks * ev

# ---------------------------------------------------------------- the rating vector
def rating_vector(mon, party=REF_PARTY, crits=False):
    """O: injury/s one monster deals the average PC (unswarmed).
       T: seconds for the whole party to drop one monster.
       E: engagement footprint."""
    O = statistics.mean(ev_attack(mon, pc, 1, crits) for pc in party)
    Rin = sum(ev_attack(pc, mon, 1, crits) for pc in party)
    T = mon.HP / Rin if Rin > 0 else float('inf')
    return dict(O=O, T=T, E=ENGAGE_CAP)

def predict_x(mon, k, party=REF_PARTY, engage=ENGAGE_CAP, crits=False, dt=0.25, max_t=4000):
    """Two-sided deterministic attrition with swarm defence decay (the v2 winner),
    now with location-aware injury rates."""
    pcs = [[pc, float(pc.HP)] for pc in party]
    mons = [float(mon.HP)] * k
    tot_m, tot_p = k * mon.HP, sum(pc.HP for pc in party)
    rin = {id(pc): ev_attack(pc, mon, 1, crits) for pc in party}
    rout = {}
    t = 0.0
    while t < max_t and mons and pcs:
        R = sum(rin[id(pc)] for pc, _ in pcs)
        if R <= 0: break
        mons[0] -= R * dt
        a = min(len(mons), len(pcs) * engage)
        if a:
            i = min(range(len(pcs)), key=lambda j: pcs[j][1])
            m = max(1, round(a / len(pcs)))
            key = (id(pcs[i][0]), m)
            if key not in rout:
                rout[key] = ev_attack(mon, pcs[i][0], m, crits)
            pcs[i][1] -= a * rout[key] * dt
        mons = [h for h in mons if h > 0]
        pcs = [p for p in pcs if p[1] > 0]
        t += dt
    dm = min(max((tot_m - sum(mons)) / tot_m, 1e-3), 1.0)
    dp = min(max((tot_p - sum(h for _, h in pcs)) / tot_p, 1e-3), 1.0)
    return math.log(dm / dp)

# ---------------------------------------------------------------- creature generator
def gen_creature(rng, i):
    ST = rng.randint(8, 22); DX = rng.randint(8, 15); HT = rng.randint(8, 14)
    HP = max(4, ST + rng.randint(-4, 8)); skill = rng.randint(9, 20)
    dice = rng.randint(1, 4); add = rng.randint(-2, 4)
    dtype = rng.choice(['cut', 'imp', 'cr', 'pi'])
    DR = rng.choice([0, 0, 1, 2, 2, 3, 4, 5, 6, 8])
    speed = round((DX + HT) / 4, 2)
    dodge = max(5, int(speed) + 3 + rng.choice([-1, 0, 0, 1]))
    parry = (3 + skill // 2 + rng.choice([0, 0, 1])) if rng.random() < 0.75 else 0
    block = (3 + skill // 2 + rng.choice([-1, 0])) if rng.random() < 0.35 else 0
    attacks = 1 if rng.random() < 0.85 else 2
    return T2(f'gen{i}', ST, DX, rng.choice([3, 4, 5, 6, 8, 10]), HT, HP,
              10 + rng.randint(-1, 3), 10 + rng.randint(-1, 2), 10 + rng.randint(-1, 3),
              speed, rng.randint(4, 9), skill, dice, add, dtype,
              attacks=attacks, atk_pen=3 if attacks > 1 else 0,
              parry=parry, block=block, dodge=dodge, DR=DR,
              CR=rng.random() < 0.25, HPT=rng.random() < 0.2, stealth=rng.randint(8, 14),
              tactics=rng.choice(['naive', 'basic', 'targeted']),
              natural=rng.random() < 0.3, resistant_weapon=rng.random() < 0.3,
              swinging=dtype in ('cut', 'cr'))

# ---------------------------------------------------------------- dataset + fit
def find_k50(c, n=60, hi=60):
    prev = None
    for k in range(1, hi + 1):
        r = S.run(REF_PARTY, [c] * k, n=n, cap=ENGAGE_CAP)
        if r['timeout'] > 0.5: return None
        if r['win_a'] <= 0.5:
            return k if prev is None else (k if abs(r['win_a'] - .5) < abs(prev[1] - .5) else prev[0])
        prev = (k, r['win_a'])
    return None

if __name__ == '__main__':
    SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    NC = int(sys.argv[2]) if len(sys.argv) > 2 else 70
    SIMS = int(sys.argv[3]) if len(sys.argv) > 3 else 250
    rng = random.Random(SEED); random.seed(SEED)
    t0 = time.time()
    creatures = [gen_creature(rng, i) for i in range(NC)]
    rows = []
    for c in creatures:
        k50 = find_k50(c)
        ks = [20, 40, 60] if k50 is None else \
             [max(1, k50 - 1), k50, k50 + 1, max(1, int(k50 * 0.6)), int(k50 * 1.6) + 1]
        for k in sorted(set(ks)):
            r = S.run(REF_PARTY, [c] * k, n=SIMS, cap=ENGAGE_CAP)
            if r['timeout'] > 0.02:
                continue
            rows.append(dict(name=c.name, k=k, win=r['win_a'],
                             x=predict_x(c, k), x_crit=predict_x(c, k, crits=True),
                             n_cer=math.log(sum(cer(t)[2] for t in REF_PARTY) / (k * cer(c)[2])),
                             n_hot=math.log(sum(hotms(t) for t in REF_PARTY) / (k * hotms(c)))))
    print(f"{len(rows)} encounters, {len(rows)*SIMS} fights, {time.time()-t0:.0f}s; "
          f"{sum(0.05 < r['win'] < 0.95 for r in rows)} in the 0.05-0.95 band", flush=True)
    names = sorted({r['name'] for r in rows}); rng.shuffle(names)
    cut = int(0.6 * len(names)); tr = set(names[:cut])
    train = [r for r in rows if r['name'] in tr]; test = [r for r in rows if r['name'] not in tr]
    print(f"train {len(train)} rows / {len(tr)} creatures | test {len(test)} rows / "
          f"{len(names)-len(tr)} creatures\n")
    print(f"{'model':34s} {'train MAE':>9s} {'test MAE':>9s} {'RMSE':>6s} {'logloss':>8s} {'within10':>9s}")
    out = {}
    for label, key in [("additive CER (ln N)", 'n_cer'), ("HotMS (ln N)", 'n_hot'),
                       ("vector v3", 'x'), ("vector v3 + critical-table term", 'x_crit')]:
        b = fit_logistic([r[key] for r in train], [r['win'] for r in train])
        mtr = metrics([apply_logistic(b, r[key]) for r in train], [r['win'] for r in train])
        mte = metrics([apply_logistic(b, r[key]) for r in test], [r['win'] for r in test])
        out[label] = dict(b0=b[0], b1=b[1], train=mtr, test=mte)
        print(f"{label:34s} {mtr['mae']:9.3f} {mte['mae']:9.3f} {mte['rmse']:6.3f} "
              f"{mte['logloss']:8.3f} {mte['within10']:8.0%}")
    print()
    for k, v in out.items():
        print(f"  {k:34s} P(win) = logistic({v['b0']:+.2f} {v['b1']:+.2f} * x)")
    best = min(out, key=lambda k: out[k]['test']['mae'])
    key = {'vector v3': 'x', 'vector v3 + critical-table term': 'x_crit'}.get(best, 'x')
    b = (out[best]['b0'], out[best]['b1'])
    cmap = {c.name: c for c in creatures}
    print(f"\nworst held-out misses ({best}):")
    for r in sorted(test, key=lambda r: -abs(apply_logistic(b, r[key]) - r['win']))[:8]:
        c = cmap[r['name']]
        print(f"  {r['name']:6s} x{r['k']:<3d} pred {apply_logistic(b, r[key]):.2f} actual {r['win']:.2f}"
              f" | sk{c.skill} {c.dice}d{c.add:+d} {c.dtype} DR{c.DR} HP{c.HP} par{c.parry} "
              f"dod{c.dodge} {c.tactics}{' nat' if c.natural else ''}")
    json.dump(dict(rows=rows, results=out), open('cer_v3_fit.json', 'w'), indent=1)
    print(f"\ntotal {time.time()-t0:.0f}s")


# ---------------------------------------------------------------- overkill cap
def ev_attack_capped(a, d, m=1, cap_frac=1.0):
    """As ev_attack, but each hit's injury is capped at cap_frac x the target's HP:
    injury beyond dropping the target does not win fights."""
    loc, da, _ = choose_attack(a, d, m=m)
    base = a.skill - (a.atk_pen if a.attacks > 1 else 0)
    net = base + PEN[loc] - 2 * da
    p = land_prob(net, best_single_defense(d, da, m))
    dr = dr_at(d, loc); mult = wound_mult(loc, a.dtype); lcap = injury_cap(loc, d.HP)
    hard = cap_frac * d.HP
    e = 0.0
    for s, pr in dice_dist(a.dice).items():
        raw = max(s + a.add, 0 if a.dtype == 'cr' else 1)
        pen = raw - dr
        if pen > 0:
            inj = max(1, int(pen * mult))
            if lcap: inj = min(inj, lcap)
            e += pr * min(inj, hard)
    return a.attacks * p * e

def predict_x_capped(mon, k, party=REF_PARTY, engage=ENGAGE_CAP, cap_frac=1.0, dt=0.25, max_t=4000):
    pcs = [[pc, float(pc.HP)] for pc in party]
    mons = [float(mon.HP)] * k
    tot_m, tot_p = k * mon.HP, sum(pc.HP for pc in party)
    rin = {id(pc): ev_attack_capped(pc, mon, 1, cap_frac) for pc in party}
    rout = {}; t = 0.0
    while t < max_t and mons and pcs:
        R = sum(rin[id(pc)] for pc, _ in pcs)
        if R <= 0: break
        mons[0] -= R * dt
        a = min(len(mons), len(pcs) * engage)
        if a:
            i = min(range(len(pcs)), key=lambda j: pcs[j][1])
            m = max(1, round(a / len(pcs)))
            key = (id(pcs[i][0]), m)
            if key not in rout:
                rout[key] = ev_attack_capped(mon, pcs[i][0], m, cap_frac)
            pcs[i][1] -= a * rout[key] * dt
        mons = [h for h in mons if h > 0]
        pcs = [p for p in pcs if p[1] > 0]
        t += dt
    dm = min(max((tot_m - sum(mons)) / tot_m, 1e-3), 1.0)
    dp = min(max((tot_p - sum(h for _, h in pcs)) / tot_p, 1e-3), 1.0)
    return math.log(dm / dp)


# ---------------------------------------------------------------- sim-consistent choice
def ev_attack_consistent(a, d, m=1, fumbles=True):
    """Location/Deceptive choice made as the simulator makes it (against an unswarmed
    defender, m=1), then evaluated against the defence d actually has with m attackers."""
    from gurps_sim2 import p_crit_fail
    loc, da, _ = choose_attack(a, d, m=1)
    base = a.skill - (a.atk_pen if a.attacks > 1 else 0)
    net = base + PEN[loc] - 2 * da
    ev = land_prob(net, best_single_defense(d, da, m)) * expected_injury_at(a, d, loc)
    if fumbles:
        ev *= (1 - p_crit_fail(net))
    return a.attacks * ev

def predict_x_consistent(mon, k, party=REF_PARTY, engage=ENGAGE_CAP, dt=0.25, max_t=4000):
    pcs = [[pc, float(pc.HP)] for pc in party]
    mons = [float(mon.HP)] * k
    tot_m, tot_p = k * mon.HP, sum(pc.HP for pc in party)
    rin = {id(pc): ev_attack_consistent(pc, mon, 1) for pc in party}
    rout = {}; t = 0.0
    while t < max_t and mons and pcs:
        R = sum(rin[id(pc)] for pc, _ in pcs)
        if R <= 0: break
        mons[0] -= R * dt
        a = min(len(mons), len(pcs) * engage)
        if a:
            i = min(range(len(pcs)), key=lambda j: pcs[j][1])
            m = max(1, round(a / len(pcs)))
            key = (id(pcs[i][0]), m)
            if key not in rout:
                rout[key] = ev_attack_consistent(mon, pcs[i][0], m)
            pcs[i][1] -= a * rout[key] * dt
        mons = [h for h in mons if h > 0]
        pcs = [p for p in pcs if p[1] > 0]
        t += dt
    dm = min(max((tot_m - sum(mons)) / tot_m, 1e-3), 1.0)
    dp = min(max((tot_p - sum(h for _, h in pcs)) / tot_p, 1e-3), 1.0)
    return math.log(dm / dp)


# ---------------------------------------------------------------- v3.1: morale
def morale_hp_fraction(mon, party=REF_PARTY):
    """Expected fraction of a monster's HP the party must remove before it is gone,
    under the house morale rule (Cowardice roll on the first hit, and again on first
    dropping below 1/3 HP).  A first-hit failure costs the party one landed blow."""
    sc = getattr(mon, 'cowardice', 0)
    if not sc:
        return 1.0
    from gurps_sim import p_success
    q = 1 - p_success(sc)                              # chance a given morale roll fails
    per_hit = []
    for pc in party:
        loc, da, _ = choose_attack(pc, mon, m=1)
        per_hit.append(expected_injury_at(pc, mon, loc))
    f1 = min(1.0, statistics.mean(per_hit) / mon.HP)
    return q * f1 + (1 - q) * (q * (2 / 3) + (1 - q) * 1.0)

def predict_x_v31(mon, k, party=REF_PARTY, engage=ENGAGE_CAP, dt=0.25, max_t=4000):
    """predict_x_consistent with each monster's effective HP scaled by morale."""
    hp_eff = mon.HP * morale_hp_fraction(mon, party)
    pcs = [[pc, float(pc.HP)] for pc in party]
    mons = [hp_eff] * k
    tot_m, tot_p = k * hp_eff, sum(pc.HP for pc in party)
    rin = {id(pc): ev_attack_consistent(pc, mon, 1) for pc in party}
    rout = {}; t = 0.0
    while t < max_t and mons and pcs:
        R = sum(rin[id(pc)] for pc, _ in pcs)
        if R <= 0: break
        mons[0] -= R * dt
        a = min(len(mons), len(pcs) * engage)
        if a:
            i = min(range(len(pcs)), key=lambda j: pcs[j][1])
            m = max(1, round(a / len(pcs)))
            key = (id(pcs[i][0]), m)
            if key not in rout:
                rout[key] = ev_attack_consistent(mon, pcs[i][0], m)
            pcs[i][1] -= a * rout[key] * dt
        mons = [h for h in mons if h > 0]
        pcs = [p for p in pcs if p[1] > 0]
        t += dt
    dm = min(max((tot_m - sum(mons)) / tot_m, 1e-3), 1.0)
    dp = min(max((tot_p - sum(h for _, h in pcs)) / tot_p, 1e-3), 1.0)
    return math.log(dm / dp)

def gen_creature_v31(rng, i):
    """v3 generator plus Cowardice (30% of creatures) and Low Pain Threshold (10%)."""
    c = gen_creature(rng, i)
    c.cowardice = rng.choice([6, 9, 12, 15]) if rng.random() < 0.3 else 0
    c.LPT = (not c.HPT) and rng.random() < 0.1
    return c


# ---------------------------------------------------------------- v3.2: morale by landed blows
def landing_rate(pc, mon):
    """Blows per second pc lands on mon (past its active defence), whatever the damage."""
    loc, da, _ = choose_attack(pc, mon, m=1)
    net = pc.skill - (pc.atk_pen if pc.attacks > 1 else 0) + PEN[loc] - 2 * da
    return pc.attacks * land_prob(net, best_single_defense(mon, da, 1))

def morale_effective_hp(mon, party=REF_PARTY):
    """Effective HP of a cowardly monster in the party's injury currency.
    It leaves after the first LANDED blow with probability q (any blow, even one its
    DR stops), else at 2/3 HP removed with probability q, else fights to the end.
    The first-blow stage costs time 1/L (L = party landing rate), which is converted
    into injury currency at the party's injury rate R."""
    sc = getattr(mon, 'cowardice', 0)
    if not sc:
        return float(mon.HP)
    from gurps_sim import p_success
    q = 1 - p_success(sc)
    L = sum(landing_rate(pc, mon) for pc in party)
    R = sum(ev_attack_consistent(pc, mon, 1) for pc in party)
    if L <= 0 or R <= 0:
        return float(mon.HP)
    return q * (R / L) + (1 - q) * (q * (2 / 3) + (1 - q)) * mon.HP

def predict_x_v32(mon, k, party=REF_PARTY, engage=ENGAGE_CAP, dt=0.25, max_t=4000):
    hp_eff = morale_effective_hp(mon, party)
    pcs = [[pc, float(pc.HP)] for pc in party]
    mons = [hp_eff] * k
    tot_m, tot_p = k * hp_eff, sum(pc.HP for pc in party)
    rin = {id(pc): ev_attack_consistent(pc, mon, 1) for pc in party}
    rout = {}; t = 0.0
    while t < max_t and mons and pcs:
        R = sum(rin[id(pc)] for pc, _ in pcs)
        if R <= 0: break
        left = R * dt                                   # carry overflow to the next monster
        while left > 0 and mons:
            use = min(left, mons[0]); mons[0] -= use; left -= use
            if mons[0] <= 1e-9: mons.pop(0)
        a = min(len(mons), len(pcs) * engage)
        if a:
            i = min(range(len(pcs)), key=lambda j: pcs[j][1])
            m = max(1, round(a / len(pcs)))
            key = (id(pcs[i][0]), m)
            if key not in rout:
                rout[key] = ev_attack_consistent(mon, pcs[i][0], m)
            pcs[i][1] -= a * rout[key] * dt
        pcs = [p for p in pcs if p[1] > 0]
        t += dt
    dm = min(max((tot_m - sum(mons)) / tot_m, 1e-3), 1.0)
    dp = min(max((tot_p - sum(h for _, h in pcs)) / tot_p, 1e-3), 1.0)
    return math.log(dm / dp)
