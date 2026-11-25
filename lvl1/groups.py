import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys, json; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import level1 as L, draft2 as D2
D2.D['Diadem snake']['adapted'] = 'TA'; L.register(D2.D)
A, F_, B, T, S, H = 'Addax calf (newborn)', 'Dorcas fawn', 'Arabian bustard', 'Spurred tortoise (young)', 'Diadem snake', 'Cape hare'
JOBS = [((S,), False, 'snakeTA'), ((A, A), False, ''), ((A, A, A), False, ''), ((F_, F_), False, ''), ((F_, F_), True, ''),
        ((A, F_), False, ''), ((A, F_), True, ''), ((B, A), False, ''), ((B, A), True, ''), ((H, F_), False, ''), ((H, F_), True, ''),
        ((T, S), False, ''), ((H, H), False, ''), ((H, H), True, ''), ((B, B), False, '')]
if __name__ == '__main__':
    from multiprocessing import Pool
    with Pool(2) as p:
        res = p.starmap(L.run, [(j[0], 600, j[1], j[2]) for j in JOBS])
    out = []
    for j, r in zip(JOBS, res):
        print(('BLIND ' if j[1] else 'head  ') + ' + '.join(j[0]), r, flush=True); out.append([list(j[0]), j[1], r])
    json.dump(out, open(_os.path.join(_HERE, 'groups.json'), 'w'), indent=1)
