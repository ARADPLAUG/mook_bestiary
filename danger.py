"""Ambush odds and ambush tiers for the final Erg Trail roster."""
import random, json, math, sys
from multiprocessing import Pool
import gurps_grap as GG
from gurps_sim3 import T3
import badger_flex   # patches break-free so Flexibility (+3) counts

R = {r['name']: r for r in json.load(open('erg_trail9_final.json'))}
R.pop('Dabb lizard (old male)', None)
for r in json.load(open('confirm10.json')): R[r['name']] = {**R.get(r['name'], {}), **r}
R['Dabb lizard'].update(tier='Standard', CR=False, HPT=False)
R['Gazelle fawn (newborn)']['tier'] = R['Goat kid (newborn, strayed)']['tier'] = 'Weak'
R['Honey badger'].update(ST=7, HP=9, dmg=[1, -3, 'cut'])
# Stealth lying in wait: skill + Coloration (+2) + Silence (+2/level), per the bestiary
STEALTH = {'Oryx calf (newborn)': 2, 'Gazelle fawn (newborn)': 9, 'Goat kid (newborn, strayed)': 1,
           'Houbara bustard': 9, 'Camel calf (newborn)': 1, 'Donkey foal (newborn)': 1,
           'Dabb lizard': 9, 'Egyptian dabb': 9, 'Camel calf': 6, 'Feral donkey foal': 4, 'Oryx calf': 8,
           'Sand gazelle (doe)': 11, 'Desert monitor (young)': 10, 'Ostrich chick': 6,
           'Sand gazelle (buck)': 11, 'Sand gazelle': 11, 'Jackal (young)': 13, 'Striped hyena (yearling)': 11,
           'Desert wolf (young)': 13, 'Ostrich (yearling)': 6, 'Caracal': 18, 'Jackal (big male)': 14,
           'Desert leopard (young)': 17, 'Striped hyena': 12, 'Honey badger': 11, 'Desert leopard': 20,
           'Erg lioness': 17, 'Ostrich (big male)': 6, 'Camel bull (in rut)': 4, 'Oryx bull': 10, 'Cheetah': 15}
HUNTERS = {'Desert monitor (young)', 'Jackal (young)', 'Desert wolf (young)', 'Caracal', 'Jackal (big male)',
           'Desert leopard (young)', 'Desert leopard', 'Erg lioness', 'Cheetah'}
MATCH = {'Weak': (1, 2), 'Standard': (1, 1), 'Elite': (2, 1), 'Apex': (4, 1), 'Boss': (8, 1)}

def mk(r):
    d = r['dmg']
    t = T3(r['name'], r['ST'], r['CO'], r['IN'], r['HT'], r['HP'], 10, r['vis'], r['HT'], r['speed'],
           r['move'], r['skill'], d[0], d[1], d[2], parry=0, dodge=r['dodge'], DR=r['DR'], CR=r['CR'],
           HPT=r['HPT'], stealth=STEALTH[r['name']], CO=r['CO'], PR=r['PR'], IN=r['IN'], AR=r['AR'],
           CH=r['CH'], SM=r['SM'], natural=True, swinging=False)
    t.cowardice = r['cow']
    t.spines = None
    if r['name'] == 'Honey badger': t.break_bonus = 3
    return t

def job(name):
    r = R[name]; t = mk(r); kp, ke = MATCH[r['tier']]
    random.seed(hash(name) % 10**6)
    base = GG.run([GG.pc6()] * kp, [t] * ke, n=1000, max_rounds=200)
    amb = GG.run([GG.pc6()] * kp, [t] * ke, n=1000, max_rounds=200, ambush='B')
    out = dict(name=name, tier=r['tier'], stealth=STEALTH[name], base=base['win_a'],
               amb=amb['win_a'], surprise=amb['surprise_rate'], death_amb=amb['a_death_any'])
    if name in HUNTERS:
        ks, ws = [kp], [amb['win_a']]
        k = kp
        while ws[-1] < 0.5 and k < 32:
            k *= 2
            w = GG.run([GG.pc6()] * k, [t], n=600, max_rounds=200, ambush='B')['win_a']
            ks.append(k); ws.append(w)
        # log-interpolate k50
        k50 = None
        for i in range(1, len(ks)):
            if ws[i - 1] < 0.5 <= ws[i]:
                a, b = math.log2(ks[i - 1]), math.log2(ks[i])
                k50 = 2 ** (a + (0.5 - ws[i - 1]) / (ws[i] - ws[i - 1]) * (b - a)); break
        if ws[0] >= 0.5: k50 = kp
        out.update(ladder=list(zip(ks, [round(w, 2) for w in ws])), k50=k50)
    return out

if __name__ == '__main__':
    names = [n for n in R]
    with Pool(2) as p:
        res = []
        for o in p.imap_unordered(job, names):
            res.append(o); print(json.dumps(o), flush=True)
    json.dump(res, open('danger.json', 'w'), indent=1)
