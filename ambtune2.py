"""Level the tiers under ambush tiers: hunters at their new slots (ambush), plus three new Elite non-hunters."""
import random, json
from multiprocessing import Pool
import gurps_grap as GG
import badger_flex           # Flexibility (+3 break free) via t.break_bonus
from ambtune import R, mk as mk_h
from danger import STEALTH
R['Honey badger (young)'] = {**R['Honey badger'], 'name': 'Honey badger (young)'}
R['Oryx (yearling)'] = {**R['Oryx bull'], 'name': 'Oryx (yearling)'}
R['Feral donkey (jenny)'] = {**R['Feral donkey foal'], 'name': 'Feral donkey (jenny)', 'cow': 9}
JOBS = [  # name, PCs, ambush?, ST range, stealth override
 ('Desert monitor (young)', 4, True, range(3, 9), None), ('Jackal (young)', 4, True, range(3, 8), None),
 ('Desert wolf (young)', 4, True, range(3, 8), None), ('Jackal (young)', 4, True, range(3, 8), 12),
 ('Desert wolf (young)', 4, True, range(3, 8), 12),
 ('Caracal', 8, True, range(7, 12), None), ('Jackal (big male)', 8, True, range(7, 13), None),
 ('Cheetah', 8, True, range(8, 12), None),
 ('Honey badger (young)', 2, False, range(3, 8), None), ('Oryx (yearling)', 2, False, range(7, 14), None),
 ('Feral donkey (jenny)', 2, False, range(9, 16), None)]
def mk(name, ST, hpx=0, st=None):
    t = GG.build7(R[name], ST, hpx)
    t.stealth = st if st is not None else STEALTH.get(name, STEALTH.get(name.replace(' (young)', ''), 10))
    if 'badger' in name: t.break_bonus = 3
    return t
def pw(job, ST, hpx=0, n=300, seed=None, amb=None):
    name, kp, a, _, st = job
    if seed is not None: random.seed(seed)
    return GG.run([GG.pc6()] * kp, [mk(name, ST, hpx, st)], n=n, max_rounds=200,
                  ambush=('B' if (a if amb is None else amb) else None))
def tune(job):
    name, kp, a, rng, st = job
    random.seed(hash((name, st)) % 10**6)
    scan = {ST: pw(job, ST)['win_a'] for ST in rng}
    near = sorted(scan, key=lambda k: abs(scan[k] - 0.5))[:2]
    best = None
    for ST in near:
        for hpx in (-1, 0, 1):
            if ST + R[name]['hp'] + hpx < 2: continue
            w = pw(job, ST, hpx, n=400)['win_a']
            if best is None or abs(w - 0.5) < abs(best[2] - 0.5): best = (ST, hpx, w)
    ST, hpx, _ = best
    r = pw(job, ST, hpx, n=1500, seed=21)
    base = pw(job, ST, hpx, n=1000, seed=22, amb=False)
    solo = GG.run([GG.pc6()], [mk(name, ST, hpx, st)], n=800, max_rounds=200)
    t = mk(name, ST, hpx, st)
    return dict(name=name, pcs=kp, ambush=a, stealth=t.stealth, ST=ST, HP=t.HP, hpx=hpx,
                dmg=[t.dice, t.add, t.dtype], skill=t.skill, dodge=t.dodge, speed=t.speed,
                p=r['win_a'], surprise=r['surprise_rate'], death=r['a_death_any'], base=base['win_a'],
                solo=solo['win_a'], scan={k: round(v, 2) for k, v in scan.items()})
if __name__ == '__main__':
    with Pool(2) as p:
        out = []
        for o in p.imap_unordered(tune, JOBS):
            out.append(o); print(json.dumps(o), flush=True)
    json.dump(out, open('ambtune2.json', 'w'), indent=1)
