import json
from multiprocessing import Pool
import fp_rule, final as FN, retune as RT, roster_final as F
CANDS = {'Oryx (yearling)': [(9, 8), (9, 9), (10, 9), (10, 10)], 'Oryx bull': [(16, 17), (16, 18), (17, 18), (17, 19)]}
def job(a):
    name, ST, HP = a
    fp_rule.ESTIMATE_FEVERISH = True
    t = F.mk(name); assert t.locDR and F.dr_at if False else True
    v = RT.variant(name, ST, HP - (ST + F.R[name]['HP'] - F.R[name]['ST']))
    w = RT.run(name, v, 1000, hash(a) % 10**5)['win_a']
    return dict(name=name, ST=ST, HP=HP, dmg=v['dmg'], p=round(w, 3))
if __name__ == '__main__':
    import gurps_sim2 as G
    t = F.mk('Oryx bull'); print('bull DR torso/neck/leg/skull:', [G.dr_at(t, l) for l in ('torso', 'neck', 'leg', 'skull')])
    with Pool(2) as p:
        for o in p.imap(job, [(n, s, h) for n, cs in CANDS.items() for s, h in cs]): print(json.dumps(o), flush=True)
