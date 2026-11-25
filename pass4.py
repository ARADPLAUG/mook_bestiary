import json
from multiprocessing import Pool
import retune as RT
C = [('Gazelle fawn (newborn)', 3, 0, {'cow': 9}), ('Gazelle fawn (newborn)', 3, 0, {'cow': 6}),
     ('Gazelle fawn (newborn)', 2, 0, {}), ('Gazelle fawn (newborn)', 3, -1, {'cow': 9}),
     ('Houbara bustard', 3, -1, {}), ('Houbara bustard', 2, 0, {}), ('Houbara bustard', 2, 1, {}),
     ('Sand gazelle (doe)', 6, 2, {}), ('Sand gazelle (doe)', 7, 1, {}), ('Sand gazelle (doe)', 8, 0, {}),
     ('Sand gazelle (doe)', 6, 1, {})]
def f(a):
    name, ST, hpx, kw = a
    v = {**RT.variant(name, ST, hpx), **kw}
    w = RT.run(name, v, 1000, hash((name, ST, hpx, str(kw))) % 10**5 + 11)['win_a']
    return dict(name=name, ST=ST, HP=v['HP'], kw=kw, p=round(w, 3))
if __name__ == '__main__':
    with Pool(2) as p:
        for o in p.imap(f, C): print(json.dumps(o), flush=True)
