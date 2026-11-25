"""Flanking, corrected geometry: re-measure Weak, Elite and Apex (Boss geometry unchanged), then retune."""
import json, sys
import sand_final
import sand_tune2 as T, roster_final as F, realistic_fix as RF, flanking as FL
from multiprocessing import Pool
S = json.load(open('sand_final4.json'))
KEYS = ('ST', 'SST', 'LST', 'HT', 'ATH', 'FORT', 'FP', 'HP', 'dmg')
NAMES = [n for n, o in S.items() if o['tier'] in ('Weak', 'Elite', 'Apex')]
CO_KEYS = ('CO', 'speed', 'dodge', 'skill')
def setup():
    RF.PI_MODE = 'fixed'; FL.FLANKING = True
    for n in S:
        if S[n]['tier'] == 'Beyond': continue
        F.R[n]['tier'] = S[n]['tier']
        for k in CO_KEYS: F.R[n][k] = S[n][k]
        b = {k: S[n][k] for k in KEYS}; b['estimate'] = S[n].get('estimate', False); T.D[n] = b
setup()
def full(n, v=None, tag='f2'):
    setup(); v = v or {k: S[n][k] for k in KEYS}
    m = T.run(n, v, 1500, T.seed(n, tag))
    o = dict(name=n, **v, p=round(m['win_a'], 3), surprise=round(m.get('surprise_rate', 0), 2), death=round(m['a_death_any'], 2), stall=round(m['timeout'], 3))
    if n in F.SURPRISERS: o['head'] = round(T.run(n, v, 800, T.seed(n, tag + 'h'), amb=False)['win_a'], 3)
    o['solo'] = round(T.run(n, v, 600, T.seed(n, tag + 's'), amb=False, kp=1)['win_a'], 3)
    o['firm'] = round(T.run(n, v, 800, T.seed(n, tag + 'f'), sand=False)['win_a'], 3)
    return o
def tune(a):
    setup(); return T.tune(a)
if __name__ == '__main__':
    mode = sys.argv[1]; out = []
    with Pool(2) as p:
        if mode == 'full':
            for o in p.imap_unordered(full, NAMES):
                out.append(o); print(json.dumps(o), flush=True)
            json.dump(out, open('flank2_full.json', 'w'), indent=1)
        else:
            jobs = [(n, range(int(a), int(b)), (0,)) for n, a, b in json.loads(sys.argv[2])]
            for o in p.imap_unordered(tune, jobs):
                out.append(o); print(json.dumps({k: o[k] for k in o if k != 'scan'}), o['scan'], flush=True)
            json.dump(out, open('flank2_tune.json', 'w'), indent=1)
