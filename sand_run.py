"""Every tiered animal at its published size: firm ground vs loose sand (same seeds)."""
import json, random, zlib
from multiprocessing import Pool
import roster_final as F, gurps_grap as GG, fp_rule, footing
D = json.load(open('final_roster.json'))
KEYS = ('ST', 'SST', 'LST', 'HT', 'ATH', 'FORT', 'FP', 'HP', 'dmg')
def job(a):
    n, sand = a
    footing.FOOTING = sand
    fp_rule.ESTIMATE_FEVERISH = bool(D[n].get('estimate'))
    t = F.mk(n, **{k: D[n][k] for k in KEYS}); t.sand = n in footing.ADAPTED
    kp, ke = F.MATCH[F.R[n]['tier']]
    random.seed(zlib.crc32(n.encode()))
    r = GG.run([GG.pc6()] * kp, [t] * ke, n=1200, max_rounds=200, ambush='B' if n in F.SURPRISERS else None)
    return dict(name=n, sand=sand, p=round(r['win_a'], 3), death=round(r['a_death_any'], 2), stall=round(r['timeout'], 3))
if __name__ == '__main__':
    names = sorted(D, key=lambda n: -F.MATCH[F.R[n]['tier']][0])
    with Pool(2) as p:
        res = list(p.imap_unordered(job, [(n, s) for n in names for s in (False, True)]))
    json.dump(res, open('sand_run.json', 'w'), indent=1)
    print('done')
