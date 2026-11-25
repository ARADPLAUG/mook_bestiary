import random, json
from multiprocessing import Pool
import gurps_grap as GG, erg_trail as E
from tune7 import ROSTER, MATCH, MR, v
R = {s['name']: (s, t) for s, t, _ in ROSTER}
R['Dabb lizard (young)'] = (v('Dabb lizard (young)'), 'Weak*')
R['Desert monitor (hatchling)'] = (R['Desert monitor (hatchling)'][0], 'Standard')
JOBS = [('Desert leopard (young)', 9, 0), ('Jackal (young)', 6, 1), ('Desert wolf (young)', 6, 0),
        ('Dabb lizard (old male)', 6, 1), ('Ostrich chick', 5, 0), ('Dabb lizard (young)', 2, 0),
        ('Desert monitor (hatchling)', 2, 0)]
def f(a):
    name, ST, hpx = a; s, tier = R[name]; kp, ke, _ = MATCH[tier]
    random.seed(4242 + ST + len(name)); t = E.build(s, ST, hpx)
    r = GG.run([GG.pc6()] * kp, [t] * ke, n=2000, max_rounds=MR)
    solo = GG.run([GG.pc6()], [t], n=1000, max_rounds=MR) if (kp, ke) != (1, 1) else r
    rock = GG.run([GG.pc6('rock')] * kp, [t] * ke, n=600, max_rounds=MR)
    return dict(name=name, tier=tier, ST=ST, HP=t.HP, CO=s['CO'], PR=s['PR'], IN=s['IN'], AR=s['AR'],
                CH=s['CH'], HT=s['HT'], speed=t.speed, move=s['move'], dodge=t.dodge, skill=t.skill,
                dmg=[t.dice, t.add, t.dtype], DR=s['DR'], SM=s['SM'], CR=s['CR'], HPT=s['HPT'],
                cow=s['cow'], vis=s['vis'], p=r['win_a'], stalemate=r['timeout'], pins=r['pins'],
                fled=r['fled_b'], death=r['a_death_any'], down=r['a_down_mean'], rounds=r['rounds'],
                solo=solo['win_a'], rock=rock['win_a'], note='')
if __name__ == '__main__':
    with Pool(2) as p: res = p.map(f, JOBS)
    old = {r['name']: r for r in json.load(open('tune7.json'))}
    for r in res: old[r['name']] = r
    json.dump(list(old.values()), open('erg_trail7_final.json', 'w'), indent=1)
    for r in res: print(r['tier'], r['name'], r['ST'], r['HP'], round(r['p'], 3), 'solo', round(r['solo'], 2), 'rock', round(r['rock'], 2), 'death', round(r['death'], 2))
