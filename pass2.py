"""Second pass: fine HP grid around the damage-step cliffs, and a believable buck."""
import json, random, sys
from multiprocessing import Pool
import retune as RT
GRID = {'Ostrich (yearling)': [(8, h) for h in range(0, 5)] + [(9, h) for h in range(-4, 1)],
        'Feral donkey (yearling)': [(9, h) for h in range(0, 5)] + [(10, h) for h in range(-4, 0)],
        'Cheetah': [(9, h) for h in (-3, -2)] + [(8, h) for h in (0, 1, 2, 3)],
        'Striped hyena': [(10, h) for h in (-3, -2, -1)] + [(9, h) for h in (0, 1, 2)],
        'Sand gazelle (buck)': [(s, h) for s in (6, 7) for h in (-3, -2, -1, 0)],
        'Camel calf': [(7, h) for h in (-3, -2, -1, 0)]}
def f(a):
    name, ST, hpx = a
    v = RT.variant(name, ST, hpx)
    if v['HP'] < 2: return None
    w = RT.run(name, v, 500, hash((name, ST, hpx)) % 10**5)['win_a']
    return dict(name=name, ST=ST, hpx=hpx, HP=v['HP'], dmg=v['dmg'], p=round(w, 3))
if __name__ == '__main__':
    jobs = [(n, s, h) for n, g in GRID.items() for s, h in g]
    with Pool(2) as p:
        for o in p.imap(f, jobs):
            if o: print(json.dumps(o), flush=True)
