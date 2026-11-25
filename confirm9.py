import random, json
from multiprocessing import Pool
import gurps_grap as GG
from tune9 import ROSTER, MATCH, A
from tune7 import MR
R = {s['name']: s for s, t, _ in ROSTER}
CH = A('Cheetah', ST=12, CO=14, PR=11, IN=4, CH=3, HT=11, dt='cut', SM=0, move=20, cow=12, vis=14, CR=True, sk=2, dmg=0, hp=-1)
DK = {**R['Feral donkey foal'], 'name': 'Donkey foal (newborn)', 'dmg': 0, 'CO': 6, 'cow': 6, 'SM': -1}
JOBS = [({**R['Gazelle fawn'], 'name': 'Gazelle fawn (newborn)', 'CO': 7}, 'Weak', 3, 0),
        ({**R['Goat kid (strayed)'], 'name': 'Goat kid (newborn, strayed)', 'CO': 7}, 'Weak', 4, -1),
        ({**R['Houbara bustard'], 'CO': 6}, 'Weak', 3, 1),
        ({**R['Camel calf (newborn)'], 'dmg': 0, 'CO': 6, 'cow': 9}, 'Weak', 5, 0),
        (DK, 'Weak', 5, -2), (CH, 'Boss', 13, 0)]
def f(a):
    s, tier, ST, hpx = a; kp, ke, _ = MATCH[tier]
    random.seed(999 + ST + len(s['name'])); t = GG.build7(s, ST, hpx)
    r = GG.run([GG.pc6()] * kp, [t] * ke, n=2000, max_rounds=MR)
    solo = GG.run([GG.pc6()], [t], n=1000, max_rounds=MR)
    rock = GG.run([GG.pc6('rock')] * kp, [t] * ke, n=600, max_rounds=MR)
    return dict(name=s['name'], tier=tier, ST=ST, HP=t.HP, CO=s['CO'], PR=s['PR'], IN=s['IN'], AR=s['AR'],
                CH=s['CH'], HT=s['HT'], speed=t.speed, move=s['move'], dodge=t.dodge, skill=t.skill,
                dmg=[t.dice, t.add, t.dtype], DR=s['DR'], SM=s['SM'], CR=s['CR'], HPT=s['HPT'],
                cow=s['cow'], vis=s['vis'], spines=s.get('spines'), p=r['win_a'], stalemate=r['timeout'],
                pins=r['pins'], fled=r['fled_b'], death=r['a_death_any'], down=r['a_down_mean'],
                rounds=r['rounds'], solo=solo['win_a'], rock=rock['win_a'], note='')
if __name__ == '__main__':
    with Pool(2) as p: res = p.map(f, JOBS)
    json.dump(res, open('confirm9.json', 'w'), indent=1)
    for r in res: print(r['tier'], r['name'], 'ST', r['ST'], 'HP', r['HP'], 'p', round(r['p'], 3), 'stal', round(r['stalemate'], 2), 'solo', round(r['solo'], 2), 'rock', round(r['rock'], 2), 'death', round(r['death'], 2), 'fled', round(r['fled'], 2), 'pins', round(r['pins'], 2))
