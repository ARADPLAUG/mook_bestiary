"""Tier matchup for the published roster; argv[1] = 'old' (current FP rule) or 'new' (user's Feverish rule)."""
import sys, json, random
from multiprocessing import Pool
import roster_final as F
import gurps_grap as GG
if len(sys.argv) > 2 and sys.argv[2] == 'new':
    import fp_rule   # noqa
def job(name):
    r = F.R[name]; kp, ke = F.MATCH[r['tier']]
    random.seed(hash(name) % 10**6 + 7)
    amb = 'B' if name in F.SURPRISERS else None
    w = GG.run([GG.pc6()] * kp, [F.mk(name)] * ke, n=int(sys.argv[1]), max_rounds=200, ambush=amb)
    out = dict(name=name, tier=r['tier'], p=round(w['win_a'], 3))
    if amb:
        h = GG.run([GG.pc6()] * kp, [F.mk(name)] * ke, n=int(sys.argv[1]) // 2, max_rounds=200)
        out['head'] = round(h['win_a'], 3)
    return out
if __name__ == '__main__':
    names = [n for n in F.NAMES if F.R[n]['tier'] != 'Beyond']
    with Pool(4) as p:
        res = list(p.imap(job, names))
    for o in res: print(json.dumps(o))
    json.dump(res, open(f"fp_check_{sys.argv[2] if len(sys.argv)>2 else 'old'}.json", 'w'), indent=1)
