import random, json
from multiprocessing import Pool
import gurps_grap as GG
from push10 import BASE
from tune7 import MR
JOBS = [({**BASE['fawn'], 'name': 'Gazelle fawn (newborn)', 'CO': 5, 'SM': -3, 'HT': 10, 'cow': 12}, 3, 0, 1, 2),
        ({**BASE['kid'], 'name': 'Goat kid (newborn, strayed)', 'CO': 6, 'SM': -2, 'cow': 9}, 4, -1, 1, 2),
        ({**BASE['dabb'], 'name': 'Dabb lizard', 'CO': 7}, 7, 0, 1, 1)]
def f(a):
    s, ST, hpx, kp, ke = a; random.seed(4321 + ST + len(s['name'])); t = GG.build7(s, ST, hpx)
    r = GG.run([GG.pc6()] * kp, [t] * ke, n=2000, max_rounds=MR)
    solo = GG.run([GG.pc6()], [t], n=1000, max_rounds=MR)
    rock = GG.run([GG.pc6('rock')] * kp, [t] * ke, n=600, max_rounds=MR)
    return dict(name=s['name'], ST=ST, HP=t.HP, CO=s['CO'], PR=s['PR'], IN=s['IN'], AR=s['AR'], CH=s['CH'],
                HT=s['HT'], speed=t.speed, move=s['move'], dodge=t.dodge, skill=t.skill, dmg=[t.dice, t.add, t.dtype],
                DR=s['DR'], SM=s['SM'], cow=s['cow'], vis=s['vis'], p=r['win_a'], stalemate=r['timeout'],
                solo=solo['win_a'], rock=rock['win_a'], death=r['a_death_any'])
if __name__ == '__main__':
    with Pool(2) as p: res = p.map(f, JOBS)
    json.dump(res, open('confirm10.json', 'w'), indent=1)
    for r in res: print(r)
