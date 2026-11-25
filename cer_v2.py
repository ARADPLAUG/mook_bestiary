"""
CER v2: vector rating + fitted combination rule, validated against the simulator.

Design decisions (user's):
  - rating output = small VECTOR per creature
  - calibrated against a FIXED REFERENCE PARTY
  - success metric = predicts party win probability

Rating vector, computed once per creature against the reference party:
    O  = expected injury/second this creature deals to the average reference PC
         (matchup-resolved, so DR thresholds are already baked in)
    T  = seconds for the reference party to drop ONE of this creature
    E  = how many of them can engage at once (engagement footprint; constant for now,
         to be driven by SM/reach once the size rules are in)

Combination rule for k identical monsters vs the reference party:
    a      = min(k, E_total)                      # monsters that can actually reach
    T_mon  = party_EHP / (a * O)                  # seconds for monsters to drop the party
    T_pty  = k * T                                # seconds for party to clear them
    x      = ln(T_mon / T_pty)
    P(win) = logistic(b0 + b1 * x)                # 2 fitted parameters

Baselines get the SAME logistic treatment on ln(N) so the comparison is fair:
additive ratings are not penalised for lacking a calibrated link function.
"""
import math, random, statistics, json
from gurps_sim import *
from real_cer import cer
from hotms import hotms

# ---------------------------------------------------------------- reference party
# PLACEHOLDER. Swap for the user's actual reference party; everything downstream
# is defined relative to whatever sits here.
REF_PARTY = [KNIGHT, SWASH, BARB]
ENGAGE_CAP = 3          # melee attackers per defender; becomes SM-driven later

def party_ehp(party):
    """Effective HP pool: raw HP, since the sim drops a PC at 0 and death-checks below."""
    return sum(t.HP for t in party)

def avg_injury_rate_party_vs(mon, party):
    """Injury/sec the whole party puts into one monster (focus fire)."""
    return sum(exp_injury(pc, mon) for pc in party)

def avg_injury_rate_mon_vs_party(mon, party):
    """Injury/sec one monster puts into the average party member."""
    return statistics.mean(exp_injury(mon, pc) for pc in party)

def rating_vector(mon, party=REF_PARTY, engage=ENGAGE_CAP):
    O = avg_injury_rate_mon_vs_party(mon, party)
    rate_in = avg_injury_rate_party_vs(mon, party)
    T = mon.HP / rate_in if rate_in > 0 else float('inf')
    return dict(O=O, T=T, E=engage)

def predict_x(vec, k, party=REF_PARTY):
    """Log time-ratio predictor. Large x -> party wins."""
    a = min(k, len(party) * vec['E'])
    if vec['O'] <= 0:
        return 20.0                      # cannot hurt the party at all
    if not math.isfinite(vec['T']):
        return -20.0                     # party cannot hurt it at all
    T_mon = party_ehp(party) / (a * vec['O'])
    T_pty = k * vec['T']
    return math.log(T_mon / T_pty)

# ---------------------------------------------------------------- creature generator
def gen_creature(rng, i):
    """Sample a plausible melee stat block across a wide design space."""
    ST = rng.randint(8, 22)
    DX = rng.randint(8, 15)
    HT = rng.randint(8, 14)
    HP = max(4, ST + rng.randint(-4, 8))
    skill = rng.randint(9, 20)
    dice = rng.randint(1, 4)
    add = rng.randint(-2, 4)
    dtype = rng.choice(['cut', 'imp', 'cr', 'pi'])
    DR = rng.choice([0, 0, 1, 2, 2, 3, 4, 5, 6, 8])
    move = rng.randint(4, 9)
    speed = round((DX + HT) / 4, 2)
    dodge = max(5, int(speed) + 3 + rng.choice([-1, 0, 0, 1]))
    has_parry = rng.random() < 0.75
    parry = (3 + skill // 2 + rng.choice([0, 0, 1])) if has_parry else 0
    has_block = rng.random() < 0.35
    block = (3 + skill // 2 + rng.choice([-1, 0])) if has_block else 0
    attacks = 1 if rng.random() < 0.85 else 2
    return T(f'gen{i}', ST, DX, 10, HT, HP, 10 + rng.randint(-1, 3), 10 + rng.randint(-1, 2),
             10 + rng.randint(-1, 3), speed, move, skill, dice, add, dtype,
             attacks=attacks, atk_pen=3 if attacks > 1 else 0,
             parry=parry, block=block, dodge=dodge,
             DR=DR, CR=rng.random() < 0.25, HPT=rng.random() < 0.2,
             stealth=rng.randint(8, 14))

# ---------------------------------------------------------------- logistic fit
def fit_logistic(xs, ys, iters=3000, lr=0.05):
    """2-parameter logistic on a single predictor, fitted by gradient descent on log-loss."""
    b0, b1 = 0.0, 1.0
    n = len(xs)
    xm = statistics.mean(xs); xs_ = [min(max(x, -20), 20) for x in xs]
    for _ in range(iters):
        g0 = g1 = 0.0
        for x, y in zip(xs_, ys):
            p = 1 / (1 + math.exp(-min(max(b0 + b1 * x, -30), 30)))
            e = p - y
            g0 += e; g1 += e * x
        b0 -= lr * g0 / n; b1 -= lr * g1 / n
    return b0, b1

def apply_logistic(b, x):
    return 1 / (1 + math.exp(-min(max(b[0] + b[1] * min(max(x, -20), 20), -30), 30)))

def metrics(pred, true):
    mae = statistics.mean(abs(p - t) for p, t in zip(pred, true))
    rmse = math.sqrt(statistics.mean((p - t) ** 2 for p, t in zip(pred, true)))
    ll = -statistics.mean(
        t * math.log(max(p, 1e-9)) + (1 - t) * math.log(max(1 - p, 1e-9))
        for p, t in zip(pred, true))
    within10 = sum(abs(p - t) <= 0.10 for p, t in zip(pred, true)) / len(pred)
    return dict(mae=mae, rmse=rmse, logloss=ll, within10=within10)


# ---------------------------------------------------------------- attrition-aware rule
def engaged_sum(k, cap):
    """Sum over the fight of how many monsters are still able to reach the party,
    measured in 'one monster killed' time units.  Sum_{j=1..k} min(j, cap)."""
    if k <= cap:
        return k * (k + 1) / 2
    return cap * (cap + 1) / 2 + (k - cap) * cap

def predict_x_attr(mon, k, party=REF_PARTY, engage=ENGAGE_CAP):
    """Closed-form attrition predictor.

    The party focus-fires, so monsters die one at a time every tau seconds.
    Damage the party absorbs before clearing the band:
        D = O * tau * S(k, cap)
    where tau = HP_mon / R_party and S is engaged_sum.  Party wins if D < its HP pool.
    Predictor is ln(pool / D): positive means the party survives the clear.
    """
    R_p = avg_injury_rate_party_vs(mon, party)
    O = avg_injury_rate_mon_vs_party(mon, party)
    if R_p <= 0:
        return -20.0
    if O <= 0:
        return 20.0
    tau = mon.HP / R_p
    D = O * tau * engaged_sum(k, len(party) * engage)
    return math.log(party_ehp(party) / D)


# ---------------------------------------------------------------- suppression term
from gurps_sim import _dice_dist, _dist, p_success, MULT

def injury_profile(a, b):
    """(P(a's attack lands), distribution of injury when it lands) for a vs b."""
    eff = a.skill - (a.atk_pen if a.attacks > 1 else 0)
    da = max(0, (eff - 14) // 2); eff2 = eff - 2 * da
    p_hit = p_success(eff2)
    ct = 4 + (1 if eff2 >= 15 else 0) + (1 if eff2 >= 16 else 0)
    p_crit = sum(_dist[3:ct + 1]) / 216
    best_def = max(b.dodge + 3,
                   (b.parry + (3 if b.fencing else 1)) if b.parry else 0,
                   (b.block + 1) if b.block else 0) - da
    p_land = p_crit + (p_hit - p_crit) * (1 - p_success(best_def))
    dist = {}
    for s, p in _dice_dist(a.dice).items():
        raw = max(s + a.add, 0 if a.dtype == 'cr' else 1)
        pen = raw - b.DR
        inj = max(1, int(pen * MULT[a.dtype])) if pen > 0 else 0
        dist[inj] = dist.get(inj, 0) + p
    return a.attacks * p_land, dist

def suppression(mon, party=REF_PARTY):
    """Fraction of its turns the monster loses to major-wound stun, plus the
    average shock penalty it is attacking under.  Returns (uptime, shock)."""
    lands = 0.0; inj_rate = 0.0; mw_rate = 0.0
    for pc in party:
        n_land, dist = injury_profile(pc, mon)
        lands += n_land
        inj_rate += n_land * sum(i * p for i, p in dist.items())
        p_mw = sum(p for i, p in dist.items() if i > mon.HP / 2)
        mw_rate += n_land * p_mw
    # Stun is a two-state process, not an accumulating debt: you are stunned or
    # you are not.  Steady-state fraction = p_in / (p_in + p_out).
    p_ht_avoid = p_success(mon.HT + (3 if mon.HPT else 0))   # HT roll vs knockdown/stun
    p_in = 1 - math.exp(-mw_rate * (1 - p_ht_avoid))         # Poisson: >=1 stunning wound
    p_out = max(p_success(mon.HT), 1e-3)                     # HT roll to recover
    downtime = p_in / (p_in + p_out)
    shock = 0 if mon.HPT else min(4.0, inj_rate)
    return 1 - downtime, shock

def predict_x_supp(mon, k, party=REF_PARTY, engage=ENGAGE_CAP, use_stun=True, use_shock=True):
    """Attrition predictor with the monster's output discounted for stun and/or shock."""
    R_p = avg_injury_rate_party_vs(mon, party)
    if R_p <= 0:
        return -20.0
    uptime, shock = suppression(mon, party)
    m = mon
    if use_shock:
        m = T(**{**mon.__dict__, 'skill': mon.skill - int(round(shock))})
    O = avg_injury_rate_mon_vs_party(m, party) * (uptime if use_stun else 1.0)
    if O <= 0:
        return 20.0
    tau = mon.HP / R_p
    D = O * tau * engaged_sum(k, len(party) * engage)
    return math.log(party_ehp(party) / D)


# ---------------------------------------------------------------- two-sided attrition
def predict_x_duel(mon, k, party=REF_PARTY, engage=ENGAGE_CAP, dt=0.25, max_t=2000):
    """Deterministic two-sided attrition. No dice: continuous HP, constant rates,
    both sides losing members as they fall.  Captures the death spiral the one-sided
    rule misses.  Returns ln(fraction of monster HP destroyed / fraction of party HP
    destroyed) at the moment one side is eliminated."""
    pcs = [[pc, float(pc.HP)] for pc in party]
    mons = [float(mon.HP) for _ in range(k)]
    tot_m = k * mon.HP
    tot_p = sum(pc.HP for pc in party)
    rates_in = {id(pc): exp_injury(pc, mon) for pc in party}      # each PC -> this monster
    rates_out = {id(pc): exp_injury(mon, pc) for pc in party}     # one monster -> that PC
    t = 0.0
    while t < max_t and mons and pcs:
        R_p = sum(rates_in[id(pc)] for pc, hp in pcs)
        if R_p <= 0:
            break
        mons[0] -= R_p * dt                                        # party focus-fires
        a = min(len(mons), len(pcs) * engage)                      # monsters that can reach
        if a > 0:
            tgt = min(range(len(pcs)), key=lambda i: pcs[i][1])    # monsters focus the weakest
            dmg = a * rates_out[id(pcs[tgt][0])] * dt
            pcs[tgt][1] -= dmg
        mons = [h for h in mons if h > 0]
        pcs = [p for p in pcs if p[1] > 0]
        t += dt
    destroyed_m = (tot_m - sum(mons)) / tot_m
    destroyed_p = (tot_p - sum(hp for _, hp in pcs)) / tot_p
    destroyed_m = min(max(destroyed_m, 1e-3), 1.0)
    destroyed_p = min(max(destroyed_p, 1e-3), 1.0)
    return math.log(destroyed_m / destroyed_p)


# ---------------------------------------------------------------- defense degradation
def mean_defense(b, m):
    """Average active defense across the m attacks a defender faces in one turn.
    Retreat applies once, Block once, each extra Parry takes -4 (-2 fencing)."""
    tot = 0.0
    parries = 0; blocked = False; retreated = False
    for _ in range(max(1, m)):
        opts = [b.dodge + (3 if not retreated else 0)]
        if b.parry:
            opts.append(b.parry - parries * (2 if b.fencing else 4)
                        + ((3 if b.fencing else 1) if not retreated else 0))
        if b.block and not blocked:
            opts.append(b.block + (1 if not retreated else 0))
        best = max(opts); tot += best
        kind = opts.index(best)
        if kind == 1 and b.parry: parries += 1
        elif b.block and not blocked and best == (b.block + (1 if not retreated else 0)): blocked = True
        retreated = True
    return tot / max(1, m)

def exp_injury_m(a, b, m=1):
    """Expected injury per second a->b when b is facing m attackers this turn."""
    eff = a.skill - (a.atk_pen if a.attacks > 1 else 0)
    da = max(0, (eff - 14) // 2); eff2 = eff - 2 * da
    p_hit = p_success(eff2)
    ct = 4 + (1 if eff2 >= 15 else 0) + (1 if eff2 >= 16 else 0)
    p_crit = sum(_dist[3:ct + 1]) / 216
    dfn = int(round(mean_defense(b, m))) - da
    p_land = p_crit + (p_hit - p_crit) * (1 - p_success(dfn))
    e = 0.0
    for s, p in _dice_dist(a.dice).items():
        raw = max(s + a.add, 0 if a.dtype == 'cr' else 1)
        pen = raw - b.DR
        if pen > 0:
            e += p * max(1, int(pen * MULT[a.dtype]))
    return a.attacks * p_land * e

def predict_x_duel2(mon, k, party=REF_PARTY, engage=ENGAGE_CAP, dt=0.25, max_t=4000):
    """Two-sided attrition with defense degradation: a defender swarmed by several
    attackers defends progressively worse, which is what makes swarms lethal."""
    pcs = [[pc, float(pc.HP)] for pc in party]
    mons = [float(mon.HP) for _ in range(k)]
    tot_m, tot_p = k * mon.HP, sum(pc.HP for pc in party)
    rate_in = {id(pc): exp_injury_m(pc, mon, 1) for pc in party}
    t = 0.0
    while t < max_t and mons and pcs:
        R_p = sum(rate_in[id(pc)] for pc, _ in pcs)
        if R_p <= 0:
            break
        mons[0] -= R_p * dt
        a = min(len(mons), len(pcs) * engage)
        if a > 0:
            tgt = min(range(len(pcs)), key=lambda i: pcs[i][1])
            per_def = max(1, round(a / len(pcs)))      # attackers piled on that PC
            dmg = a * exp_injury_m(mon, pcs[tgt][0], per_def) * dt
            pcs[tgt][1] -= dmg
        mons = [h for h in mons if h > 0]
        pcs = [p for p in pcs if p[1] > 0]
        t += dt
    dm = min(max((tot_m - sum(mons)) / tot_m, 1e-3), 1.0)
    dp = min(max((tot_p - sum(hp for _, hp in pcs)) / tot_p, 1e-3), 1.0)
    return math.log(dm / dp)
