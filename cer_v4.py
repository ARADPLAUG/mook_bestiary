"""
CER v4: the vector rating rebuilt on simulator v3 (attribute-driven tactics, Martial
Arts maneuvers, campaign optional rules), fitted and validated the same way:
creatures generated from the campaign's attribute system, encounters around each
creature's 50% band size, train/test split by creature, fitted logistic link.

Per creature, against the reference party, the rating computes:
  - its typical maneuver against each PC (from its own tactics) and the injury per
    second that delivers, including how a PC's defence decays under several attackers;
  - the PCs' typical maneuver against it and their injury per second, given the
    defences its maneuver leaves it (an All-Out Attacker has none);
  - whether its group focuses fire (CH 4+), which decides how attackers stack;
  - its effective HP under the Cowardice morale rule.
A short deterministic two-sided attrition run turns these into x; P(win)=logistic(b0+b1 x).
"""
import math, random, statistics, json, sys, time
import gurps_sim3 as S
from gurps_sim3 import T3, C3, strike_ev, e_inj, choose_maneuver, options_ev, policy, coordinates
from gurps_sim import p_success

REF_PARTY = S.PARTY3            # PLACEHOLDER reference party
ENGAGE_CAP = 3

# ---------------------------------------------------------------- per-pair rates
def ev_of(c, tgt, o):
    """Expected injury per turn of option o (same formulas as options_ev)."""
    t = c.t; base = c.base_skill(tgt); dfn = tgt.defense_value(c)[1]
    rs = 3 if t.wm else 6
    def st(mod=0, dmg=0, tel=False, n=None):
        n = t.attacks if n is None else n
        return n * strike_ev(t, tgt.t, base + mod, dfn, dmg, tel)[2]
    if o in ('attack',): return st()
    if o == 'committed_det': return st(2)
    if o == 'aoa_det': return st(4)
    if o == 'aod': return 0.0
    if policy(t)['chooser'] == 'ev':
        tab = options_ev(c, tgt, [tgt])
        if o in tab: return tab[o][1]
    return st()

def typical(att_t, def_t, def_profile='attack', j_prior=0):
    """(option, ev per turn, own defence profile) for att vs def, def having already
    defended j_prior times this turn."""
    a = C3(att_t, 1, 0); d = C3(def_t, 0, 0)
    C3.NOW = 1
    d.maneuver = def_profile
    o, prof = choose_maneuver(a, d, [d])
    for _ in range(j_prior):
        d.defense_value(a, mutate=True)
    return o, ev_of(a, d, o), prof

_PAIR = {}
def pair(mon, pc, m):
    """Monster's injury/s on pc when pc faces m attackers (mean over the m), the
    monster's defence profile, and the pc's injury/s on the monster."""
    key = (id(mon), id(pc), m)
    if key not in _PAIR:
        random.seed(12345)
        o_m, ev0, prof_m = typical(mon, pc)
        evs = [typical(mon, pc, j_prior=j)[1] for j in range(m)] if m > 1 else [ev0]
        o_p, ev_p, _ = typical(pc, mon, def_profile=prof_m)
        _PAIR[key] = (statistics.mean(evs), prof_m, ev_p)
    return _PAIR[key]

def morale_hp(mon, party):
    sc = getattr(mon, 'cowardice', 0)
    if not sc:
        return float(mon.HP)
    q = 1 - p_success(sc)
    L = R = 0.0
    for pc in party:
        _, prof_m, ev_p = pair(mon, pc, 1)
        a = C3(pc, 0, 0); d = C3(mon, 1, 0); d.maneuver = prof_m
        loc, da, ev = strike_ev(pc, mon, a.base_skill(d), d.defense_value(a)[1])
        per_hit = e_inj(pc, mon, loc)
        R += ev_p
        L += ev_p / per_hit if per_hit > 0 else 0
    if L <= 0 or R <= 0:
        return float(mon.HP)
    return q * (R / L) + (1 - q) * (q * (2 / 3) + (1 - q)) * mon.HP

def predict_x(mon, k, party=REF_PARTY, engage=ENGAGE_CAP, dt=0.25, max_t=4000):
    hp_m = morale_hp(mon, party)
    focus = coordinates(mon)
    pcs = [[pc, float(pc.HP)] for pc in party]
    mons = [hp_m] * k
    tot_m, tot_p = k * hp_m, sum(pc.HP for pc in party)
    t = 0.0
    while t < max_t and mons and pcs:
        R = sum(pair(mon, pc, 1)[2] for pc, _ in pcs)
        if R <= 0: break
        left = R * dt
        while left > 0 and mons:
            use = min(left, mons[0]); mons[0] -= use; left -= use
            if mons[0] <= 1e-9: mons.pop(0)
        n = len(mons)
        order = sorted(range(len(pcs)), key=lambda i: pcs[i][1]) if focus else list(range(len(pcs)))
        alloc = [0] * len(pcs)
        if focus:                                    # fill the weakest first, cap per PC
            for i in order:
                take = min(engage, n); alloc[i] = take; n -= take
        else:                                        # spread round-robin
            i = 0
            while n > 0 and any(a < engage for a in alloc):
                if alloc[order[i % len(order)]] < engage:
                    alloc[order[i % len(order)]] += 1; n -= 1
                i += 1
        for i, a in enumerate(alloc):
            if a:
                pcs[i][1] -= a * pair(mon, pcs[i][0], a)[0] * dt
        pcs = [p for p in pcs if p[1] > 0]
        t += dt
    dm = min(max((tot_m - sum(mons)) / tot_m, 1e-3), 1.0)
    dp = min(max((tot_p - sum(h for _, h in pcs)) / tot_p, 1e-3), 1.0)
    return math.log(dm / dp)

# ---------------------------------------------------------------- generator
def gen_creature(rng, i):
    """Creatures from the campaign's attribute system.  People: every attribute 6-14,
    10 average.  Animals: IN 0-5, AR 0-3, CH 0-5 per the user's tables; CO and PR
    span weak to athletic.  Basic Speed = (CO+PR)/4 (as on the character sheet)."""
    tri = lambda lo, hi: int(round(rng.triangular(lo, hi, (lo + hi) / 2)))
    animal = rng.random() < 0.4
    if animal:
        CO, PR, IN, AR, CH = tri(4, 14), tri(2, 12), rng.randint(0, 5), rng.randint(0, 3), rng.randint(0, 5)
        ST = rng.randint(6, 24); HT = tri(8, 14)
        skill = max(6, min(18, CO + rng.randint(0, 4)))
        dtype = rng.choice(['cut', 'imp', 'cr', 'pi'])
        dice = max(1, min(4, ST // 7 + rng.randint(-1, 1))); add = rng.randint(-2, 3)
        DR = rng.choice([0, 0, 1, 1, 2, 3, 4])
        parry = (3 + skill // 2) if rng.random() < 0.2 else 0
        block = 0
    else:
        CO, PR, IN, AR, CH = (tri(6, 14) for _ in range(5))
        ST = tri(7, 18); HT = tri(6, 14)
        skill = max(9, min(20, CO + rng.randint(-1, 6)))
        dtype = rng.choice(['cut', 'imp', 'cr', 'pi'] if AR >= 5 else ['cr'])
        dice = max(1, min(4, ST // 6 + rng.randint(-1, 1))); add = rng.randint(-2, 3)
        DR = rng.choice([0, 0, 1, 2, 2, 3, 4, 5, 6])
        parry = 3 + skill // 2
        block = (3 + skill // 2) if (AR >= 5 and rng.random() < 0.35) else 0
    speed = (CO + PR) / 4
    HP = max(4, ST + rng.randint(-2, 8))
    c = T3(f'gen{i}', ST, CO, IN, HT, HP, rng.randint(8, 14), tri(6, 14), rng.randint(8, 14),
           speed, max(3, int(speed) + rng.randint(-1, 3)), skill, dice, add, dtype,
           parry=parry, block=block, dodge=int(speed) + 3, DR=DR,
           CR=rng.random() < 0.25, HPT=rng.random() < 0.15, stealth=tri(6, 15),
           CO=CO, PR=PR, IN=IN, AR=AR, CH=CH, wm=rng.random() < 0.05,
           aggressive=(IN == 1 and rng.random() < 0.5), resistant_weapon=rng.random() < 0.3,
           swinging=dtype in ('cut', 'cr'))
    c.cowardice = rng.choice([6, 9, 12, 15]) if (IN >= 1 and rng.random() < 0.3) else 0
    c.LPT = (not c.HPT) and rng.random() < 0.1
    return c

# ---------------------------------------------------------------- dataset
def win_at(c, k, n):
    r = S.run(REF_PARTY, [c] * k, n=n, cap=ENGAGE_CAP)
    return r['win_a'], r['timeout'], r['fled_b']

def find_k50(c, n=60, hi=64):
    """Doubling then bisection for the band size where the party wins ~50%."""
    lo_k, hi_k = 0, 1
    while hi_k <= hi:
        w, to, _ = win_at(c, hi_k, n)
        if to > 0.5: return None
        if w <= 0.5: break
        lo_k, hi_k = hi_k, hi_k * 2
    else:
        return None
    while hi_k - lo_k > 1:
        mid = (lo_k + hi_k) // 2
        w, to, _ = win_at(c, mid, n)
        if w <= 0.5: hi_k = mid
        else: lo_k = mid
    return max(1, hi_k)

def rows_for(args):
    c, seed, sims = args
    random.seed(seed)
    k50 = find_k50(c)
    ks = [24, 48, 64] if k50 is None else \
         sorted({max(1, k50 - 1), k50, k50 + 1, max(1, int(k50 * 0.6)), int(k50 * 1.6) + 1})
    out = []
    from real_cer import cer
    from hotms import hotms
    from cer_v3 import predict_x_v32
    for k in ks:
        w, to, fled = win_at(c, k, sims)
        if to > 0.02: continue
        out.append(dict(name=c.name, k=k, win=w, fled=fled,
                        x4=predict_x(c, k),
                        x32=predict_x_v32(c, k),
                        n_cer=math.log(sum(cer(t)[2] for t in REF_PARTY) / (k * max(1, cer(c)[2]))),
                        n_hot=math.log(sum(hotms(t) for t in REF_PARTY) / (k * max(1e-6, hotms(c))))))
    return out

if __name__ == '__main__':
    from multiprocessing import Pool
    from cer_v2 import fit_logistic, apply_logistic, metrics
    SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 9
    NC = int(sys.argv[2]) if len(sys.argv) > 2 else 70
    SIMS = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    rng = random.Random(SEED); t0 = time.time()
    cs = [gen_creature(rng, i) for i in range(NC)]
    with Pool(2) as pool:
        rows = [r for part in pool.imap(rows_for, [(c, SEED * 1000 + i, SIMS) for i, c in enumerate(cs)])
                for r in part]
    print(f"{len(rows)} encounters, {len(rows) * SIMS} fights, {time.time() - t0:.0f}s; "
          f"{sum(0.05 < r['win'] < 0.95 for r in rows)} in the 0.05-0.95 band", flush=True)
    names = sorted({r['name'] for r in rows}); rng.shuffle(names)
    tr = set(names[:int(0.6 * len(names))])
    train = [r for r in rows if r['name'] in tr]; test = [r for r in rows if r['name'] not in tr]
    print(f"train {len(train)} / test {len(test)} rows\n")
    print(f"{'model':36s} {'test MAE':>9s} {'RMSE':>6s} {'logloss':>8s} {'within10':>9s}")
    out = {}
    for label, key in [("additive CER", 'n_cer'), ("HotMS", 'n_hot'),
                       ("previous vector rating (v3.2)", 'x32'), ("vector rating v4", 'x4')]:
        b = fit_logistic([r[key] for r in train], [r['win'] for r in train])
        m = metrics([apply_logistic(b, r[key]) for r in test], [r['win'] for r in test])
        out[label] = dict(b0=b[0], b1=b[1], **m)
        print(f"{label:36s} {m['mae']:9.3f} {m['rmse']:6.3f} {m['logloss']:8.3f} {m['within10']:8.0%}")
    cmap = {c.name: c for c in cs}
    b = (out["vector rating v4"]['b0'], out["vector rating v4"]['b1'])
    def grp(label, f):
        g = {}
        for r in rows: g.setdefault(f(cmap[r['name']]), []).append(apply_logistic(b, r['x4']) - r['win'])
        print(label, {k: (len(v), round(statistics.mean(v), 3)) for k, v in sorted(g.items(), key=str)})
    print()
    grp("bias by IN band:", lambda c: 'IN0-1' if c.IN <= 1 else 'IN2-3' if c.IN <= 3 else 'IN4-5' if c.IN <= 5 else 'person')
    grp("bias by coordination:", lambda c: coordinates(c))
    grp("bias by Cowardice:", lambda c: c.cowardice)
    print(f"\nlink: P(win) = logistic({b[0]:+.2f} {b[1]:+.2f} * x)")
    json.dump(dict(rows=rows, results=out), open('cer_v4_fit.json', 'w'), indent=1)
    print(f"total {time.time() - t0:.0f}s")


# ================================================================= v4.1 structural fixes
N_EXTRA = {'rapid': 1, 'aoa_double': 1, 'committed_rapid': 1, 'aoa_rapid': 1}

_PR = {}
def party_rate(mon, party, prof_m):
    """Party injury/s on one monster under focus fire: each PC attacks after the
    monster has already defended against every earlier attack this turn (extra
    parries -4, Limiting Dodges -1 per dodge...)."""
    key = (id(mon), tuple(id(p) for p in party), prof_m)
    if key not in _PR:
        random.seed(12345)
        j = 0; R = 0.0
        for pc in sorted(party, key=lambda t: -t.speed):
            o, ev, _ = typical(pc, mon, def_profile=prof_m, j_prior=j)
            R += ev
            j += pc.attacks + N_EXTRA.get(o, 0)
        _PR[key] = R
    return _PR[key]

def concentrates(mon):
    """Coordinated groups focus fire; so, in effect, do creatures that each pick the
    quickest kill, because they all pick the same victim."""
    return coordinates(mon) or policy(mon)['target'] == 'best'

def predict_x41(mon, k, party=REF_PARTY, engage=ENGAGE_CAP, dt=0.25, max_t=4000):
    hp_m = morale_hp(mon, party)
    focus = concentrates(mon)
    prof_m = pair(mon, party[0], 1)[1]
    pcs = [[pc, float(pc.HP)] for pc in party]
    mons = [hp_m] * k
    tot_m, tot_p = k * hp_m, sum(pc.HP for pc in party)
    t = 0.0
    while t < max_t and mons and pcs:
        R = party_rate(mon, [pc for pc, _ in pcs], prof_m)
        if R <= 0: break
        left = R * dt
        while left > 0 and mons:
            use = min(left, mons[0]); mons[0] -= use; left -= use
            if mons[0] <= 1e-9: mons.pop(0)
        n = len(mons)
        order = sorted(range(len(pcs)), key=lambda i: pcs[i][1]) if focus else list(range(len(pcs)))
        alloc = [0] * len(pcs)
        if focus:
            for i in order:
                take = min(engage, n); alloc[i] = take; n -= take
        else:
            i = 0
            while n > 0 and any(a < engage for a in alloc):
                if alloc[order[i % len(order)]] < engage:
                    alloc[order[i % len(order)]] += 1; n -= 1
                i += 1
        for i, a in enumerate(alloc):
            if a:
                pcs[i][1] -= a * pair(mon, pcs[i][0], a)[0] * dt
        pcs = [p for p in pcs if p[1] > 0]
        t += dt
    dm = min(max((tot_m - sum(mons)) / tot_m, 1e-3), 1.0)
    dp = min(max((tot_p - sum(h for _, h in pcs)) / tot_p, 1e-3), 1.0)
    return math.log(dm / dp)


# ================================================================= v4.2 morale fix
_LR = {}
def party_landing(mon, party, prof_m):
    """(landing rate L, injury rate R) of the focused party on one monster, with the
    monster's defence decaying over the turn exactly as in party_rate."""
    key = (id(mon), tuple(id(p) for p in party), prof_m)
    if key not in _LR:
        random.seed(12345)
        j = 0; L = R = 0.0
        for pc in sorted(party, key=lambda t: -t.speed):
            o, ev, _ = typical(pc, mon, def_profile=prof_m, j_prior=j)
            a = C3(pc, 0, 0); d = C3(mon, 1, 0); C3.NOW = 1; d.maneuver = prof_m
            for _ in range(j): d.defense_value(a, mutate=True)
            loc, da, _ = strike_ev(pc, mon, a.base_skill(d), d.defense_value(a)[1])
            per_hit = e_inj(pc, mon, loc)
            R += ev
            if per_hit > 0: L += ev / per_hit
            j += pc.attacks + N_EXTRA.get(o, 0)
        _LR[key] = (L, R)
    return _LR[key]

def morale_hp42(mon, party):
    """Expected HP-equivalent a cowardly monster absorbs before it is gone.  A monster
    that flees on the first landed blow costs one blow's worth of party time (R/L),
    capped at its HP; otherwise it absorbs 2/3 of its HP, rolls again, and fights on."""
    sc = getattr(mon, 'cowardice', 0)
    if not sc:
        return float(mon.HP)
    q = 1 - p_success(sc)
    prof_m = pair(mon, party[0], 1)[1]
    L, R = party_landing(mon, party, prof_m)
    if L <= 0 or R <= 0:
        return float(mon.HP)
    b = min(R / L, mon.HP)
    return q * b + (1 - q) * (q * (2 / 3) + (1 - q)) * mon.HP

def predict_x42(mon, k, party=REF_PARTY, engage=ENGAGE_CAP):
    global morale_hp
    saved = morale_hp
    morale_hp = morale_hp42
    try:
        return predict_x41(mon, k, party, engage)
    finally:
        morale_hp = saved


# ================================================================= v4.3: option-consistent
#   landing rates, and PC choices made under the number of attackers they really face
OPT_MODS = {'attack': (0, 0, False), 'committed_det': (2, 0, False), 'committed_str': (0, 1, False),
            'aoa_det': (4, 0, False), 'aoa_double': (0, 0, False), 'defensive': (0, None, False),
            'telegraphic': (0, 0, True), 'aoa_feint': (0, 0, False), 'feint': (0, 0, False),
            'ruse': (0, 0, False), 'beat': (0, 0, False), 'evaluate': (0, 0, False)}

def typical_m(att_t, def_t, def_profile='attack', j_prior=0, n_threats=1):
    """As typical(), but the attacker weighs its options knowing n_threats foes are on
    it, and also returns the location its chosen option actually aims at."""
    a = C3(att_t, 1, 0); d = C3(def_t, 0, 0)
    C3.NOW = 1
    d.maneuver = def_profile
    extra = [C3(def_t, 0, i + 1) for i in range(max(0, n_threats - 1))]
    for e in extra: e.maneuver = def_profile
    o, prof = choose_maneuver(a, d, [d] + extra)
    for _ in range(j_prior):
        d.defense_value(a, mutate=True)
    ev = ev_of(a, d, o)
    rs = 3 if att_t.wm else 6
    if o in ('rapid', 'committed_rapid', 'aoa_rapid'):
        mod = {'rapid': -rs, 'committed_rapid': 2 - rs, 'aoa_rapid': 4 - rs}[o]; dmg = 0; tel = False
    elif o == 'aoa_str':
        mod, dmg, tel = 0, S.dmg_bonus(att_t, 'aoa_str'), False
    else:
        mod, dmg, tel = OPT_MODS.get(o, (0, 0, False))
        if dmg is None: dmg = S.dmg_bonus(att_t, 'defensive')
    loc, _, _ = strike_ev(att_t, def_t, a.base_skill(d) + mod, d.defense_value(a, telegraphic=tel)[1], dmg, tel)
    return o, ev, prof, e_inj(att_t, def_t, loc, dmg)

_PL = {}
def party_LR(mon, pcs_alloc, prof_m):
    """(L, R) for the focused party, each PC choosing under the attackers on it."""
    key = (id(mon), tuple((id(p), a) for p, a in pcs_alloc), prof_m)
    if key not in _PL:
        random.seed(12345)
        j = 0; L = R = 0.0
        for pc, n_on in sorted(pcs_alloc, key=lambda x: -x[0].speed):
            o, ev, _, per_hit = typical_m(pc, mon, def_profile=prof_m, j_prior=j, n_threats=max(1, n_on))
            R += ev
            if per_hit > 0: L += ev / per_hit
            j += pc.attacks + N_EXTRA.get(o, 0)
        _PL[key] = (L, R)
    return _PL[key]

def alloc_attackers(mon, pcs_hp, n, engage=ENGAGE_CAP):
    focus = concentrates(mon)
    order = sorted(range(len(pcs_hp)), key=lambda i: pcs_hp[i]) if focus else list(range(len(pcs_hp)))
    alloc = [0] * len(pcs_hp)
    if focus:
        for i in order:
            take = min(engage, n); alloc[i] = take; n -= take
    else:
        i = 0
        while n > 0 and any(a < engage for a in alloc):
            if alloc[order[i % len(order)]] < engage:
                alloc[order[i % len(order)]] += 1; n -= 1
            i += 1
    return alloc

def morale_hp43(mon, party, alloc):
    sc = getattr(mon, 'cowardice', 0)
    if not sc:
        return float(mon.HP)
    q = 1 - p_success(sc)
    prof_m = pair(mon, party[0], 1)[1]
    L, R = party_LR(mon, list(zip(party, alloc)), prof_m)
    if L <= 0 or R <= 0:
        return float(mon.HP)
    b = min(R / L, mon.HP)
    return q * b + (1 - q) * (q * (2 / 3) + (1 - q)) * mon.HP

def predict_x43(mon, k, party=REF_PARTY, engage=ENGAGE_CAP, dt=0.25, max_t=4000):
    prof_m = pair(mon, party[0], 1)[1]
    alloc0 = alloc_attackers(mon, [pc.HP for pc in party], k, engage)
    hp_m = morale_hp43(mon, party, alloc0)
    pcs = [[pc, float(pc.HP)] for pc in party]
    mons = [hp_m] * k
    tot_m, tot_p = k * hp_m, sum(pc.HP for pc in party)
    t = 0.0
    while t < max_t and mons and pcs:
        alloc = alloc_attackers(mon, [h for _, h in pcs], len(mons), engage)
        _, R = party_LR(mon, [(pc, a) for (pc, _), a in zip(pcs, alloc)], prof_m)
        if R <= 0: break
        left = R * dt
        while left > 0 and mons:
            use = min(left, mons[0]); mons[0] -= use; left -= use
            if mons[0] <= 1e-9: mons.pop(0)
        alloc = alloc_attackers(mon, [h for _, h in pcs], len(mons), engage)
        for i, a in enumerate(alloc):
            if a:
                pcs[i][1] -= a * pair(mon, pcs[i][0], a)[0] * dt
        pcs = [p for p in pcs if p[1] > 0]
        t += dt
    dm = min(max((tot_m - sum(mons)) / tot_m, 1e-3), 1.0)
    dp = min(max((tot_p - sum(h for _, h in pcs)) / tot_p, 1e-3), 1.0)
    return math.log(dm / dp)


# ================================================================= v4.4: per-blow removal
from gurps_sim2 import KNOCKDOWN_MOD, HEAD as _HEAD

def p_knockout(mon, loc, per_hit):
    """Chance one landed blow at loc knocks the monster out (B420): a knockdown roll
    happens on a major wound, or on any head/vitals injury that causes shock; failure
    by 5+ or a critical failure is unconsciousness."""
    if per_hit <= 0:
        return 0.0
    major = per_hit > mon.HP / 2
    shock = (not mon.HPT) and per_hit >= (mon.HP // 10 if mon.HP >= 20 else 1)
    if not (major or (loc in _HEAD | {'vitals'} and shock)):
        return 0.0
    eff = mon.HT + (3 if mon.HPT else 0) - (4 if getattr(mon, 'LPT', False) else 0)
    if major:
        eff += KNOCKDOWN_MOD.get(loc, 0)
    from gurps_sim import _dist
    from gurps_sim2 import crit_fail
    return sum(_dist[r] for r in range(3, 19) if crit_fail(r, eff) or r - eff >= 5) / 216

_PB = {}
def blow_profile(mon, pcs_alloc, prof_m):
    """(L, R, p_ko): landing rate, injury rate, and the landing-weighted chance a
    landed blow knocks the monster out."""
    key = (id(mon), tuple((id(p), a) for p, a in pcs_alloc), prof_m)
    if key not in _PB:
        random.seed(12345)
        j = 0; L = R = K = 0.0
        for pc, n_on in sorted(pcs_alloc, key=lambda x: -x[0].speed):
            o, ev, _, per_hit = typical_m(pc, mon, def_profile=prof_m, j_prior=j, n_threats=max(1, n_on))
            a = C3(pc, 0, 0); d = C3(mon, 1, 0); C3.NOW = 1; d.maneuver = prof_m
            for _ in range(j): d.defense_value(a, mutate=True)
            rs = 3 if pc.wm else 6
            mod = {'rapid': -rs, 'committed_rapid': 2 - rs, 'aoa_rapid': 4 - rs}.get(o, OPT_MODS.get(o, (0,))[0])
            loc, _, _ = strike_ev(pc, mon, a.base_skill(d) + mod, d.defense_value(a)[1])
            R += ev
            if per_hit > 0:
                l = ev / per_hit; L += l; K += l * p_knockout(mon, loc, per_hit)
            j += pc.attacks + N_EXTRA.get(o, 0)
        _PB[key] = (L, R, K / L if L > 0 else 0.0)
    return _PB[key]

def effective_hp44(mon, party, alloc):
    """Expected injury a monster absorbs before it leaves the fight, blow by blow:
    each landed blow does b injury and may knock it out (p_ko); with Cowardice it
    rolls to flee on the first landed blow and on first dropping below 1/3 HP."""
    prof_m = pair(mon, party[0], 1)[1]
    L, R, p_ko = blow_profile(mon, list(zip(party, alloc)), prof_m)
    if L <= 0 or R <= 0:
        return float(mon.HP)
    b = R / L
    sc = getattr(mon, 'cowardice', 0)
    q = (1 - p_success(sc)) if sc else 0.0
    alive, absorbed, dealt = 1.0, 0.0, 0.0
    third_done = False
    while dealt < mon.HP and alive > 1e-6:
        step = min(b, mon.HP - dealt)
        absorbed += alive * step
        if dealt == 0.0:
            alive *= (1 - q)                          # fear on the first landed blow
        dealt += step
        alive *= (1 - p_ko)                           # knocked out by this blow
        if not third_done and dealt > 2 * mon.HP / 3:
            third_done = True; alive *= (1 - q)       # fear below 1/3 HP
    return absorbed

def predict_x44(mon, k, party=REF_PARTY, engage=ENGAGE_CAP, dt=0.25, max_t=4000):
    prof_m = pair(mon, party[0], 1)[1]
    alloc0 = alloc_attackers(mon, [pc.HP for pc in party], k, engage)
    hp_m = effective_hp44(mon, party, alloc0)
    pcs = [[pc, float(pc.HP)] for pc in party]
    mons = [hp_m] * k
    tot_m, tot_p = k * hp_m, sum(pc.HP for pc in party)
    t = 0.0
    while t < max_t and mons and pcs:
        alloc = alloc_attackers(mon, [h for _, h in pcs], len(mons), engage)
        _, R, _ = blow_profile(mon, [(pc, a) for (pc, _), a in zip(pcs, alloc)], prof_m)
        if R <= 0: break
        left = R * dt
        while left > 0 and mons:
            use = min(left, mons[0]); mons[0] -= use; left -= use
            if mons[0] <= 1e-9: mons.pop(0)
        alloc = alloc_attackers(mon, [h for _, h in pcs], len(mons), engage)
        for i, a in enumerate(alloc):
            if a:
                pcs[i][1] -= a * pair(mon, pcs[i][0], a)[0] * dt
        pcs = [p for p in pcs if p[1] > 0]
        t += dt
    dm = min(max((tot_m - sum(mons)) / tot_m, 1e-3), 1.0)
    dp = min(max((tot_p - sum(h for _, h in pcs)) / tot_p, 1e-3), 1.0)
    return math.log(dm / dp)
