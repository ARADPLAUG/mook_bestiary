"""Partial Injuries audit: every tiered creature on sand under PI current / fixed / off (paired seeds),
plus firm ground with the fix."""
import json, sys
import sand_final
import sand_tune2 as T, roster_final as F, realistic_fix as RF
from multiprocessing import Pool
S = json.load(open('sand_final3.json'))
KEYS = ('ST','SST','LST','HT','ATH','FORT','FP','HP','dmg','CO','speed','dodge','skill')
def job(a):
    n, mode, sand, nf = a
    RF.PI_MODE = mode
    o = S[n]; F.R[n]['tier'] = o['tier']
    v = {k: o[k] for k in KEYS}
    m = T.run(n, v, nf, T.seed(n, 'ri', sand), sand=sand)
    return n, mode, sand, round(m['win_a'], 3), round(m['a_death_any'], 3), round(m['timeout'], 3)
if __name__ == '__main__':
    names = [n for n, o in S.items() if o['tier'] != 'Beyond']
    jobs = [(n, md, True, 1000) for n in names for md in ('current', 'fixed', 'off')] + [(n, 'fixed', False, 800) for n in names]
    out = []
    with Pool(2) as p:
        for r in p.imap_unordered(job, jobs):
            out.append(r); print(r, flush=True)
    json.dump(out, open('ri_run.json', 'w'))
