"""Flanking: full figures for the Apex/Boss creatures kept at their size, and the Beyond curves."""
import json
from flank_tune import setup, S, KEYS, T, F
from multiprocessing import Pool
KEEP = ['Ostrich chick', 'Sand gazelle (buck)', 'Striped hyena (yearling)', 'Honey badger (young)', 'Honey badger',
        'Desert wolf (young)', 'Striped hyena', 'Cheetah']
BEY = ['Ostrich (big male)', 'Camel bull (in rut)', 'Oryx bull', 'Caracal', 'Jackal (big male)', 'Crested porcupine',
       'Desert leopard (young)', 'Desert leopard', 'Erg lioness']
def full(n):
    setup(); v = {k: S[n][k] for k in KEYS}
    m = T.run(n, v, 1500, T.seed(n, 'flk'))
    o = dict(name=n, p=round(m['win_a'], 3), surprise=round(m.get('surprise_rate', 0), 2), death=round(m['a_death_any'], 2))
    if n in F.SURPRISERS: o['head'] = round(T.run(n, v, 800, T.seed(n, 'flkh'), amb=False)['win_a'], 3)
    o['solo'] = round(T.run(n, v, 600, T.seed(n, 'flks'), amb=False, kp=1)['win_a'], 3)
    o['firm'] = round(T.run(n, v, 800, T.seed(n, 'flkf'), sand=False)['win_a'], 3)
    return o
def bey(a):
    n, k, mode = a; setup(); F.R[n]['tier'] = 'Beyond'; v = {k_: S[n][k_] for k_ in KEYS}
    m = T.run(n, v, 300, T.seed(n, k, mode, 'flk'), kp=k, amb=(mode != 'head'), sand=(mode != 'firm'))
    return dict(name=n, k=k, mode=mode, p=round(m['win_a'], 3), surprise=round(m.get('surprise_rate', 0), 2), death=round(m['a_death_any'], 2))
if __name__ == '__main__':
    out = {'keep': [], 'beyond': []}
    with Pool(2) as p:
        for o in p.imap_unordered(full, KEEP): out['keep'].append(o); print(o, flush=True)
        jobs = [(n, k, 'sand') for n in BEY for k in (8, 12, 16, 24, 32)] + [(n, 8, 'firm') for n in BEY]
        jobs += [(n, 8, 'head') for n in ('Caracal', 'Jackal (big male)', 'Desert leopard', 'Erg lioness')] + [('Desert leopard (young)', 4, 'head'), ('Desert leopard (young)', 4, 'sand')]
        for o in p.imap_unordered(bey, jobs): out['beyond'].append(o); print(o, flush=True)
    json.dump(out, open('flank_confirm.json', 'w'), indent=1)
