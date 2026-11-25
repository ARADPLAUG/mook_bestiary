import random, json
from multiprocessing import Pool
import gurps_grap as GG
from tune8 import ROSTER
from tune7 import MATCH, MR, v
R = {s['name']: (s, t) for s, t, _ in ROSTER}
JOBS = [('Camel calf', 8, 0, {'CO': 10}), ('Camel calf', 8, 0, {'CO': 11}), ('Caracal', 9, -1, {}),
        ('Desert leopard (young)', 11, 0, {}), ('Ostrich (big male)', 22, 0, {})]
def f(a):
    name, ST, hpx, kw = a; s0, tier = R[name]; s = {**s0, **kw}; kp, ke, _ = MATCH[tier]
    random.seed(777 + ST + len(kw)); t = GG.build7(s, ST, hpx)
    r = GG.run([GG.pc6()] * kp, [t] * ke, n=2000, max_rounds=MR)
    solo = GG.run([GG.pc6()], [t], n=1000, max_rounds=MR) if (kp, ke) != (1, 1) else r
    rock = GG.run([GG.pc6('rock')] * kp, [t] * ke, n=600, max_rounds=MR)
    return dict(name=name, tier=tier, ST=ST, HP=t.HP, CO=s['CO'], PR=s['PR'], IN=s['IN'], AR=s['AR'],
                CH=s['CH'], HT=s['HT'], speed=t.speed, move=s['move'], dodge=t.dodge, skill=t.skill,
                dmg=[t.dice, t.add, t.dtype], DR=s['DR'], SM=s['SM'], CR=s['CR'], HPT=s['HPT'],
                cow=s['cow'], vis=s['vis'], spines=s.get('spines'), p=r['win_a'], stalemate=r['timeout'],
                pins=r['pins'], fled=r['fled_b'], death=r['a_death_any'], down=r['a_down_mean'],
                rounds=r['rounds'], solo=solo['win_a'], rock=rock['win_a'], note='')
def beyond(a):
    name, ST, kp = a; random.seed(ST + kp)
    s = {'Lion': v('Erg lion'), 'Leopard': v('Desert leopard'), 'Porcupine': R['Crested porcupine'][0]}[name]
    r = GG.run([GG.pc6()] * kp, [GG.build7(s, ST)], n=400, max_rounds=MR)
    return name, ST, kp, round(r['win_a'], 2)
if __name__ == '__main__':
    with Pool(2) as p:
        res = p.map(f, JOBS)
        bey = p.map(beyond, [('Lion', 21, 8), ('Lion', 21, 16), ('Lion', 26, 16), ('Leopard', 18, 8),
                             ('Leopard', 18, 16), ('Porcupine', 7, 16)])
    for r in res: print(r['tier'], r['name'], r['CO'], r['ST'], r['HP'], round(r['p'], 3), 'solo', round(r['solo'], 2), 'rock', round(r['rock'], 2), 'death', round(r['death'], 2), 'down', round(r['down'], 1))
    for b in bey: print('beyond', b)
    json.dump(dict(res=res, beyond=bey), open('confirm8.json', 'w'), indent=1)
