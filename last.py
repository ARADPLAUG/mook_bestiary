import json, random
from multiprocessing import Pool
import retune as RT, roster_final as F, gurps_grap as GG, fp_rule, final as FN
def job(a):
    kind = a[0]
    if kind == 'doe':
        fp_rule.ESTIMATE_FEVERISH = True
        FN.PICK['Sand gazelle (doe)'] = (8, 8)
        o = FN.job('Sand gazelle (doe)'); o['estimate'] = True; return o
    _, name, ST, k, ke = a
    v = RT.variant(name, ST, 0)
    out = {}
    for on in (False, True):
        fp_rule.ESTIMATE_FEVERISH = on; random.seed(77)
        r = GG.run([GG.pc6()] * k, [F.mk(name, **v)] * ke, n=800, max_rounds=200)
        out[on] = round(r['win_a'], 3)
    return dict(name=name, ST=ST, HP=v['HP'], dmg=v['dmg'], k=k, ke=ke, head_off=out[False], head_on=out[True])
if __name__ == '__main__':
    with Pool(2) as p:
        for o in p.imap_unordered(job, [('doe',), ('x', 'Dabb lizard', 2, 1, 2), ('x', 'Caracal', 2, 2, 1),
                                        ('x', 'Dabb lizard', 2, 1, 1)]):
            print(json.dumps(o), flush=True)
