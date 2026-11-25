from partial_dr2 import full
from multiprocessing import Pool
import json
J = [('Striped hyena', dict(LST=9)), ('Striped hyena', dict(LST=9, HP=11)), ('Striped hyena', dict(HP=7)), ('Striped hyena', dict(LST=9, HP=7)), ('Striped hyena', dict(LST=8))]
if __name__ == '__main__':
    out = []
    with Pool(2) as p:
        for o in p.imap_unordered(full, J): out.append(o); print({k: o[k] for k in ('u', 'LST', 'SST', 'HP', 'dmg', 'p', 'firm', 'solo', 'death')}, flush=True)
    json.dump(out, open('partial_dr3.json', 'w'), indent=1)
