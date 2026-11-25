"""Flanking: re-measure Apex and Boss on sand (PI fixed, partial DR), then retune."""
import json, sys
import sand_final
import sand_tune2 as T, roster_final as F, realistic_fix as RF, flanking as FL
from multiprocessing import Pool
RF.PI_MODE = 'fixed'
S = json.load(open('sand_final3.json'))
KEYS = ('ST', 'SST', 'LST', 'HT', 'ATH', 'FORT', 'FP', 'HP', 'dmg')
NAMES = [n for n, o in S.items() if o['tier'] in ('Apex', 'Boss')]
def setup():
    RF.PI_MODE = 'fixed'; FL.FLANKING = True
    for n in NAMES:
        F.R[n]['tier'] = S[n]['tier']
        b = {k: S[n][k] for k in KEYS}; b['estimate'] = S[n].get('estimate', False); T.D[n] = b
setup()
def measure(n):
    setup(); v = {k: S[n][k] for k in KEYS}
    return n, round(T.run(n, v, 600, T.seed(n, 'flank'))['win_a'], 3)
def tune(a):
    setup(); return T.tune(a)
if __name__ == '__main__':
    mode = sys.argv[1]
    with Pool(2) as p:
        if mode == 'measure':
            for r in p.imap_unordered(measure, NAMES): print(r, S[r[0]]['p'], flush=True)
        else:
            out = []
            jobs = [(n, range(int(a), int(b)), (0,)) for n, a, b in json.loads(sys.argv[2])]
            for o in p.imap_unordered(tune, jobs):
                out.append(o); print(json.dumps({k: o[k] for k in o if k != 'scan'}), o['scan'], flush=True)
            json.dump(out, open('flank_tune.json', 'w'), indent=1)
