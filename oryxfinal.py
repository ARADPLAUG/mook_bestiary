import json
from multiprocessing import Pool
import fp_rule, final as FN
FN.PICK['Oryx (yearling)'] = (9, 8); FN.PICK['Oryx bull'] = (16, 18)
def job(n):
    fp_rule.ESTIMATE_FEVERISH = True
    o = FN.job(n); o['estimate'] = True; return o
if __name__ == '__main__':
    with Pool(2) as p:
        res = list(p.imap(job, ['Oryx bull', 'Oryx (yearling)']))
    D = json.load(open('final_roster.json'))
    for o in res: D[o['name']] = o; print(json.dumps(o))
    json.dump(D, open('final_roster.json', 'w'), indent=1)
