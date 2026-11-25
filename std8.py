import random
from multiprocessing import Pool
import gurps_grap as GG
from tune7 import v
PORC = dict(name='Crested porcupine', st=(6, 10), ST=8, hp=2, CO=8, PR=6, IN=2, AR=0, CH=1, HT=13, sk=0,
            dmg=0, dt='imp', fixed=(1, 0), spines=(1, 0), DR=0, SM=-2, move=4, CR=False, HPT=False,
            cow=12, vis=10, note='Quilled rodent; rushes backwards to drive its quills in.')
EGDABB = dict(name='Egyptian dabb', st=(6, 10), ST=8, hp=1, CO=7, PR=6, IN=1, AR=0, CH=1, HT=13, sk=1,
              dmg=0, dt='cr', DR=1, SM=-2, move=5, CR=False, HPT=False, cow=6, vis=11,
              note='The largest spiny-tailed lizard, three-quarters of a metre long.')
OLD = v('Dabb lizard (adult)', 'Dabb lizard (old male)', CO=9)
def f(a):
    s, ST = a; random.seed(ST * 17 + len(s['name'])); t = GG.build7(s, ST)
    r = GG.run([GG.pc6()], [t], n=700, max_rounds=200)
    return s['name'], ST, t.HP, f"{t.dice}d{t.add:+d}", round(r['win_a'], 2), round(r['timeout'], 2), round(r['pins'], 2), round(r['fled_b'], 2)
if __name__ == '__main__' and len(__import__('sys').argv) == 1:
    jobs = [(PORC, 5), (PORC, 7), (PORC, 9), (EGDABB, 6), (EGDABB, 8), (EGDABB, 10), (OLD, 5), (OLD, 6), (OLD, 7)]
    with Pool(2) as p:
        for x in p.imap(f, jobs): print(x, flush=True)
CALF = dict(name='Camel calf', st=(8, 14), ST=10, hp=0, CO=8, PR=6, IN=3, AR=0, CH=3, HT=12, sk=0,
            dmg=1, dt='cr', DR=0, SM=1, move=8, CR=False, HPT=False, cow=9, vis=11,
            note='A strayed dromedary calf: kicks and bites when cornered.')
GAZ = dict(name='Sand gazelle', st=(5, 9), ST=7, hp=0, CO=12, PR=8, IN=3, AR=0, CH=3, HT=11, sk=0,
           dmg=0, dt='imp', DR=0, SM=0, move=14, CR=False, HPT=False, cow=6, vis=13,
           note='Rhim gazelle; a cornered buck butts and hooks with its horns.')
def g(a):
    s, ST = a; random.seed(ST * 19 + len(s['name'])); t = GG.build7(s, ST)
    out = [s['name'], ST, t.HP, f"{t.dice}d{t.add:+d}"]
    for kp in (1, 2):
        r = GG.run([GG.pc6()] * kp, [t], n=500, max_rounds=200)
        out += [kp, round(r['win_a'], 2), round(r['pins'], 2), round(r['fled_b'], 2)]
    return out
if __name__ == '__main__' and len(__import__('sys').argv) > 1:
    jobs = [(CALF, 8), (CALF, 11), (CALF, 14), (GAZ, 5), (GAZ, 7), (GAZ, 9), (PORC, 6), (PORC, 9)]
    with Pool(2) as p:
        for x in p.imap(g, jobs): print(x, flush=True)
