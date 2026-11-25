"""Wrapper on vs off at the final sizes (same seeds), tier matchup only."""
import json, sys
from multiprocessing import Pool
import retune as RT, fp_rule, final as FN
def job(a):
    name, on = a
    fp_rule.ESTIMATE_FEVERISH = on
    v = FN.over(name)
    w = RT.run(name, v, 1000, hash(name) % 10**5 + 555)['win_a']
    return dict(name=name, on=on, p=round(w, 3))
if __name__ == '__main__':
    names = sorted(FN.PICK, key=lambda n: -RT.F.MATCH[RT.F.R[n]['tier']][0])
    with Pool(2) as p:
        for o in p.imap_unordered(job, [(n, on) for n in names for on in (False, True)]):
            print(json.dumps(o), flush=True)
