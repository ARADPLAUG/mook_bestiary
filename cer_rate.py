"""
Rate a creature for the campaign: CER v5 = its measured 50% band size (k50).

k50 is how many of the creature the reference party can fight at even odds,
found by simulation (gurps_sim3).  Win chance against a band of k:

    P(party wins) = logistic(s * ln(k50 / k))     (s = the creature's own steepness)

Validated by 5-fold cross-validation over 70 creatures and 330 encounters (66,000
fights): mean error 0.052, 90% of encounters within 10 points.  The analytic
estimate cer_v4.predict_x44 (no simulation) has mean error 0.162 and can serve as a
quick first guess.

Usage:   python3 cer_rate.py            (rates the sample creatures)
In code: k50, table = rate(template)
"""
import math, random, sys
import gurps_sim3 as S
import cer_v4 as V

B0, B1 = -0.05, 4.55

def p_win(k50, k):
    if k50 is None:
        return 1.0
    return 1 / (1 + math.exp(-(B0 + B1 * math.log(k50 / k))))

def k50_of(t, party=V.REF_PARTY, seed=1, cap=64):
    random.seed(seed)
    win = lambda k, n: S.run(party, [t] * k, n=n, cap=V.ENGAGE_CAP)['win_a']
    lo, hi = 0, 1
    while hi <= cap:
        if win(hi, 60) <= 0.5: break
        lo, hi = hi, hi * 2
    else:
        return None                                   # party beats 64 of them
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if win(mid, 80) <= 0.5: hi = mid
        else: lo = mid
    w_lo = win(lo, 120) if lo else 1.0
    w_hi = win(hi, 120)
    f = (w_lo - 0.5) / (w_lo - w_hi) if w_lo != w_hi else 0.5
    return max(lo, 0.5) + f * (hi - max(lo, 0.5))

def curve_of(t, party=V.REF_PARTY, seed=1, n=250):
    """Measure the creature's own win curve: a rough k50 first, then win rates at four
    band sizes around it, fitted as  logit P = s * (ln k50 - ln k).
    Returns (k50, s); k50 None means the party beats any band up to 64."""
    k0 = k50_of(t, party, seed)
    if k0 is None:
        return None, None
    random.seed(seed + 1)
    ks = sorted({max(1, round(k0 * f)) for f in (0.7, 0.9, 1.1, 1.35)})
    pts = []
    for k in ks:
        w = S.run(party, [t] * k, n=n, cap=V.ENGAGE_CAP)['win_a']
        pts.append((k, min(max(w, 0.02), 0.98)))
    xs = [math.log(k) for k, _ in pts]; ys = [math.log(w / (1 - w)) for _, w in pts]
    ws = [w * (1 - w) for _, w in pts]
    W = sum(ws); mx = sum(a * b for a, b in zip(ws, xs)) / W; my = sum(a * b for a, b in zip(ws, ys)) / W
    sxx = sum(a * (x - mx) ** 2 for a, x in zip(ws, xs)); sxy = sum(a * (x - mx) * (y - my) for a, x, y in zip(ws, xs, ys))
    if sxx <= 0 or sxy >= 0:
        return k0, B1
    s = -sxy / sxx
    k50 = math.exp(mx + my / s)
    return k50, s

def p_win2(k50, s, k):
    if k50 is None:
        return 1.0
    return 1 / (1 + math.exp(-s * math.log(k50 / k)))

def rate(t, party=V.REF_PARTY):
    k50, s = curve_of(t, party)
    sizes = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32]
    return k50, s, {k: round(p_win2(k50, s, k), 2) for k in sizes}

if __name__ == '__main__':
    for t in (S.ORC3, S.OGRE3, S.WOLF3, S.BOAR3, S.GOBLIN3):
        k50, s, tab = rate(t)
        print(f"{t.name:8s} k50 {('>64' if k50 is None else f'{k50:.1f}'):>5s}  steepness "
              f"{('-' if s is None else f'{s:.1f}'):>4s}   P(party wins) by band size: " +
              "  ".join(f"{k}:{p:.2f}" for k, p in tab.items()))
