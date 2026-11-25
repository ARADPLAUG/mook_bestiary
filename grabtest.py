import sys, json, random
from multiprocessing import Pool
import retune as RT, gurps_grap as GG
CASES = [('Feral donkey (yearling)', 9, 0), ('Feral donkey (yearling)', 10, 0), ('Ostrich (yearling)', 8, 0),
         ('Ostrich (yearling)', 9, 0), ('Cheetah', 8, 0), ('Cheetah', 9, -1)]
def f(a):
    name, ST, hpx, bias = a
    GG.GRAB_BIAS = bias
    w = RT.run(name, RT.variant(name, ST, hpx), 400, 99)
    return dict(name=name, ST=ST, bias=bias, p=round(w['win_a'], 3), grabs=round(w['grabs'], 2), pins=round(w['pins'], 2))
if __name__ == '__main__':
    jobs = [c + (b,) for c in CASES for b in (0.0, 1e6, -1e6)]
    with Pool(2) as p:
        for o in p.imap(f, jobs): print(json.dumps(o), flush=True)
