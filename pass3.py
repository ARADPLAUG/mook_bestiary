"""Third pass: candidate sizes at n=1000 for animals the tuner left outside 45-55%."""
import json
from multiprocessing import Pool
import retune as RT
C = {'Camel bull (in rut)': [(29, 0), (29, 1), (29, 2), (29, 3), (30, -3)],
     'Ostrich (big male)': [(21, 0), (21, 1), (22, -1), (22, -2)],
     'Striped hyena': [(10, -1), (10, -2), (9, 1), (9, 2)],
     'Ostrich (yearling)': [(13, -1), (13, 0), (13, 1), (14, -1), (14, -2)],
     'Cheetah': [(9, -1), (9, 0), (10, -1), (10, 0)],
     'Sand gazelle (doe)': [(6, 0), (6, 1), (7, -1), (7, -2)],
     'Sand gazelle (buck)': [(4, 0), (5, 0), (6, 0), (6, -1), (7, 0)],
     'Feral donkey foal': [(8, 0), (8, 1), (9, -1), (9, -2)],
     'Gazelle fawn (newborn)': [(3, 0), (3, 1), (4, 0), (3, 0, 8), (3, 1, 8), (4, 0, 8)],
     'Houbara bustard': [(3, 0), (3, 1), (4, 0), (3, 0, 6), (3, 1, 6), (4, 0, 6)]}
def f(a):
    name, c = a; ST, hpx = c[:2]
    v = RT.variant(name, ST, hpx)
    if len(c) > 2: v['stealth'] = c[2]
    w = RT.run(name, v, 1000, hash((name, c)) % 10**5 + 3)['win_a']
    return dict(name=name, c=c, HP=v['HP'], dmg=v['dmg'], p=round(w, 3))
if __name__ == '__main__':
    jobs = [(n, c) for n, cs in C.items() for c in cs]
    jobs.sort(key=lambda j: -RT.F.MATCH[RT.F.R[j[0]]['tier']][0])
    with Pool(2) as p:
        for o in p.imap_unordered(f, jobs): print(json.dumps(o), flush=True)
