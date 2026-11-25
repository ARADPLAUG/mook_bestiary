"""One Cripple only.  Step 1: settle which animals he can't beat (0% -> Beyond Boss).
Step 2: pairs, trios and realistic mixes of the rest, for the budget."""
import json, sys
from multiprocessing import Pool
import play_model as P
BORDER = ['Caracal', 'Camel bull (in rut)', 'Cheetah', 'Jackal (big male)', 'Desert wolf (young)', 'Jackal (young)',
          'Oryx (yearling)', 'Striped hyena', 'Oryx bull']
def border(n): return n, P.play([n], 1, 3000, 'border')
def grp(a):
    label, names = a; return label, names, P.play(names, 1, 600, 'lone')
if __name__ == '__main__':
    if sys.argv[1] == 'border':
        with Pool(2) as p:
            out = {n: r for n, r in p.imap_unordered(border, BORDER)}
        for n, r in out.items(): print(n, r['win'])
        json.dump(out, open('lone_border.json', 'w'), indent=1)
    else:
        groups = json.load(open('lone_groups.json'))
        res = []
        with Pool(2) as p:
            for r in p.imap_unordered(grp, list(groups.items())): res.append(r); print(json.dumps(r), flush=True)
        json.dump(res, open('lone_groups_res.json', 'w'), indent=1)
