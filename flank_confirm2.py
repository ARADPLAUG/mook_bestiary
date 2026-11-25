import json, ast
from flank_tune import setup, S, KEYS, T, F
from multiprocessing import Pool
BEY = ['Ostrich (big male)', 'Camel bull (in rut)', 'Oryx bull', 'Caracal', 'Jackal (big male)', 'Crested porcupine',
       'Desert leopard (young)', 'Desert leopard', 'Erg lioness']
def bey(a):
    n, k, mode = a; setup(); F.R[n]['tier'] = 'Beyond'; v = {k_: S[n][k_] for k_ in KEYS}
    T.D.setdefault(n, dict(v, estimate=False))
    m = T.run(n, v, 300, T.seed(n, k, mode, 'flk'), kp=k, amb=(mode != 'head'), sand=(mode != 'firm'))
    return dict(name=n, k=k, mode=mode, p=round(m['win_a'], 3), surprise=round(m.get('surprise_rate', 0), 2), death=round(m['a_death_any'], 2))
if __name__ == '__main__':
    done = {(o['name'], o['k'], o['mode']) for o in (ast.literal_eval(l) for l in open('flank_confirm.out') if l.startswith("{'name'")) if 'k' in o}
    jobs = [(n, k, 'sand') for n in BEY for k in (8, 12, 16, 24, 32)] + [(n, 8, 'firm') for n in BEY]
    jobs += [(n, 8, 'head') for n in ('Caracal', 'Jackal (big male)', 'Desert leopard', 'Erg lioness')] + [('Desert leopard (young)', 4, 'head'), ('Desert leopard (young)', 4, 'sand')]
    jobs = [j for j in jobs if j not in done]
    with Pool(2) as p:
        for o in p.imap_unordered(bey, jobs): print(o, flush=True)
