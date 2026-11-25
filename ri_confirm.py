import json, sand_final, sand_tune2 as T, roster_final as F, realistic_fix as RF
from multiprocessing import Pool
from ri_run import S, KEYS
NAMES = ['Feral donkey (yearling)', 'Feral dog', 'Houbara bustard', 'Camel calf', 'Feral donkey foal', 'Oryx calf', 'Striped hyena (yearling)', 'Jackal (young)', 'Cheetah', 'Donkey foal (weeks old)']
def job(n):
    RF.PI_MODE = 'fixed'; o = S[n]; F.R[n]['tier'] = o['tier']
    v = {k: o[k] for k in KEYS}
    return n, round(T.run(n, v, 2000, T.seed(n, 'ri2'))['win_a'], 3)
if __name__ == '__main__':
    with Pool(2) as p:
        for r in p.imap_unordered(job, NAMES): print(r, flush=True)
