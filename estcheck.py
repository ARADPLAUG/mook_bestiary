import json, sys
from multiprocessing import Pool
def f(a):
    name, wrap = a
    import retune as RT, fp_rule
    from gurps_sim3 import C3
    if not wrap: C3.defense_value = fp_rule._dv
    v = RT.variant(name, RT.F.R[name]['ST'], 0)
    w = RT.run(name, v, 1000, 4242)
    return dict(name=name, wrap=wrap, p=round(w['win_a'], 3), grabs=round(w['grabs'], 2), pins=round(w['pins'], 2))
if __name__ == '__main__':
    jobs = [(n, w) for n in ('Gazelle fawn (newborn)', 'Houbara bustard', 'Oryx calf (newborn)', 'Camel calf') for w in (True, False)]
    with Pool(2) as p:
        for o in p.imap(f, jobs): print(json.dumps(o), flush=True)
