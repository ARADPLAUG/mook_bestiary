"""Who notices whom on the way in (GM, 2026-12-27).

Bowl: the animal lies at the centre, 30 yards from the crest: 19 yards of loose slope, then 11 of firm floor.
He covers 1 yard a second on the slope.  Looking takes a Ready, which still allows a step (1 yard).
A non-hider looks each second (Vision +10 plain sight, range, -1 per failed look); once it notices him it gets up
and goes straight for him.  From then on he rolls each second: Vision 6 +10 + SM + range - Cryptic Coloration
(1/level moving, 2/level still) - 1 per earlier roll.  A roll that can't be made (under 3) isn't an attempt.  The penalty never resets (GM).
A hider waits: Stealth (lying still) once, at -5 unless it has a burrow.  Hidden, he rolls a Quick Contest
(no +10, no Cryptic); not hidden, it's in plain sight and he rolls as above, against a still animal.
"""
import itertools
P3 = {}
for _a in itertools.product(range(1, 7), repeat=3): P3[sum(_a)] = P3.get(sum(_a), 0) + 1 / 216
CREST, FLOOR, PCV = 30, 11, 6
def ps(tn): return 0.0 if tn < 3 else sum(v for s, v in P3.items() if s <= 4 or s <= min(tn, 16))
def rng(d):
    for lim, pen in ((2, 0), (3, -1), (5, -2), (7, -3), (10, -4), (15, -5), (20, -6), (30, -7), (50, -8)):
        if d <= lim: return pen
    return -9
def seen_seq(tns, reset=None):
    """chance that at least one of the rolls succeeds; -1 per earlier roll (reset: per range band)."""
    miss, k, band = 1.0, 0, None
    for i, tn in enumerate(tns):
        if reset is not None and reset[i] != band: k, band = 0, reset[i]
        if tn - k < 3: continue
        miss *= 1 - ps(tn - k); k += 1
    return 1 - miss
def charge(d, at, getup=1):
    """distances at which he may roll while it gets up and runs in from the centre; he's `at` yards from it."""
    pos, he, out, mp = 0.0, float(at), [], d['move']
    for _ in range(getup): out.append(he - pos); he -= 1
    while True:
        left = mp
        while left > 0 and pos < he - 1:
            c = 1.0 if pos < FLOOR else 1.5 + (0 if d.get('adapted') else 1)
            if left < c: break
            left -= c; pos += 1
        if pos >= he - 1: return out
        out.append(he - pos); he -= 1
def nonhider(d, getup=1, reset=False):
    tot, p_left, he = 0.0, 1.0, CREST
    for k in range(60):
        q = ps(d['vis'] + 10 + rng(he) - k) if he > 1 else 1.0
        if q == 0: q = ps(3)
        ds = charge(d, he, getup)
        t = [PCV + 10 + d['SM'] - d.get('cryptic', 0) + rng(x) for x in ds]
        tot += p_left * q * seen_seq(t, [rng(x) for x in ds] if reset else None)
        p_left *= 1 - q; he -= 1
        if p_left < 1e-6: break
    return tot
def hider(d, burrow=False, look_from=CREST, reset=False):
    st = d['stealth'] - (0 if burrow else 5)
    ds = [x for x in range(look_from, 1, -1)]
    bands = [rng(x) for x in ds] if reset else None
    plain = seen_seq([PCV + 10 + d['SM'] - 2 * d.get('cryptic', 0) + rng(x) for x in ds], bands)
    tot = 0.0
    for r, pr in P3.items():
        hid = st >= 3 and (r <= 4 or r <= st)
        if not hid: tot += pr * plain; continue
        m = max(0, st - r); miss, k, band = 1.0, 0, None      # he must win the Contest: margin over its margin
        for x in ds:
            if reset and rng(x) != band: k, band = 0, rng(x)
            tn = PCV + d['SM'] + rng(x) - k
            if tn < 3: continue
            k += 1; miss *= 1 - sum(v for s, v in P3.items() if tn - s > m)
        tot += pr * (1 - miss)
    return tot

def notices(d):
    """chance he notices this animal before it strikes, by the GM's rulings of 2026-12-27."""
    if d.get('cant_stand'):                            # it can't come to him: a still animal in plain sight
        return seen_seq([PCV + 10 + d['SM'] - 2 * d.get('cryptic', 0) + rng(x) for x in range(CREST, 1, -1)])
    if d.get('stealth') is None: return nonhider(d, 0 if d.get('low') else 1)
    return hider(d, burrow=bool(d.get('burrow')))
