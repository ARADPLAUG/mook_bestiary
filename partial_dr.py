"""2026-11-24: partial DR (torso and neck only; 0 on skull, face, groin, limbs, hands, feet) for the
striped hyenas, the young desert wolf, the leopards and the Erg lioness.  Retune the tiered three on
sand (Partial Injuries fixed), re-run the Beyond cats."""
import json, sys
import sand_final
import sand_tune2 as T, roster_final as F, realistic_fix as RF
from multiprocessing import Pool
RF.PI_MODE = 'fixed'
S = json.load(open('sand_final3.json'))
PARTIAL = dict(F.ORYX_HIDE)
WHO = ['Striped hyena (yearling)', 'Striped hyena', 'Desert wolf (young)', 'Desert leopard (young)', 'Desert leopard', 'Erg lioness']
KEYS = ('ST', 'SST', 'LST', 'HT', 'ATH', 'FORT', 'FP', 'HP', 'dmg')
def setup():
    for n in WHO:
        F.R[n]['locDR'] = PARTIAL; F.R[n]['tier'] = S[n]['tier']
        b = {k: S[n][k] for k in KEYS}; b['estimate'] = S[n].get('estimate', False); T.D[n] = b
setup()
def tune(a):
    setup(); RF.PI_MODE = 'fixed'
    o = T.tune(a)
    o['now'] = round(T.run(a[0], {k: S[a[0]][k] for k in KEYS}, 1000, T.seed(a[0], 'pdr-now'))['win_a'], 3)
    return o
def beyond(a):
    setup(); RF.PI_MODE = 'fixed'
    n, k, mode = a; v = {k_: S[n][k_] for k_ in KEYS}
    if mode == 'sand': m = T.run(n, v, 300, T.seed(n, k, 'pdr'), kp=k)
    elif mode == 'head': m = T.run(n, v, 300, T.seed(n, k, 'pdrh'), kp=k, amb=False)
    else: m = T.run(n, v, 300, T.seed(n, k, 'pdrf'), kp=k, sand=False)
    return dict(name=n, k=k, mode=mode, p=round(m['win_a'], 3), surprise=round(m.get('surprise_rate', 0), 2), death=round(m['a_death_any'], 2))
if __name__ == '__main__':
    out = {'tune': [], 'beyond': []}
    with Pool(2) as p:
        for o in p.imap_unordered(tune, [(n, range(-2, 3), (0,)) for n in WHO[:3]]):
            out['tune'].append(o); print(json.dumps({k: o[k] for k in o if k != 'scan'}), o['scan'], flush=True)
        jobs = [(n, k, 'sand') for n in WHO[3:] for k in (8, 16, 24, 32)] + [('Desert leopard (young)', 4, 'sand'), ('Desert leopard (young)', 12, 'sand'), ('Desert leopard (young)', 20, 'sand')]
        jobs += [(n, 8, 'head') for n in WHO[3:]] + [('Desert leopard (young)', 4, 'head')]
        jobs += [(n, k, 'firm') for n in WHO[3:] for k in (8, 12, 16, 24)]
        for o in p.imap_unordered(beyond, jobs):
            out['beyond'].append(o); print(o, flush=True)
    json.dump(out, open('partial_dr.json', 'w'), indent=1)
