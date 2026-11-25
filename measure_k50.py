import json, random, sys
from multiprocessing import Pool
import cer_v4 as V
def k50_for(args):
    c, seed = args
    random.seed(seed)
    # finer than find_k50: bisection with more fights, then a geometric interpolation
    lo, hi = 0, 1
    while hi <= 64:
        w, to, _ = V.win_at(c, hi, 60)
        if w <= 0.5: break
        lo, hi = hi, hi * 2
    else:
        return c.name, None
    while hi - lo > 1:
        mid = (lo + hi) // 2
        w, to, _ = V.win_at(c, mid, 80)
        if w <= 0.5: hi = mid
        else: lo = mid
    w_lo = V.win_at(c, max(1, lo), 120)[0] if lo else 1.0
    w_hi = V.win_at(c, hi, 120)[0]
    f = (w_lo - 0.5) / (w_lo - w_hi) if w_lo != w_hi else 0.5
    return c.name, max(lo, 0.5) + f * (hi - max(lo, 0.5))
if __name__ == '__main__':
    rng = random.Random(9); cs = [V.gen_creature(rng, i) for i in range(70)]
    res = {}
    with Pool(2) as p:
        for name, v in p.imap_unordered(k50_for, [(c, 777000 + i) for i, c in enumerate(cs)]):
            res[name] = v
            with open('k50_progress.txt', 'a') as f: f.write(f"{name} {v}\n")
    json.dump(res, open('k50_measured.json', 'w'))
    print("done", sum(v is None for v in res.values()), "unbounded")
