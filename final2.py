"""Full figures for the animals whose PCs fight better anticipating Feverish Defense."""
import json
from multiprocessing import Pool
import fp_rule, final as FN
ON = ['Camel bull (in rut)', 'Oryx bull', 'Cheetah', 'Caracal', 'Honey badger', 'Desert wolf (young)',
      'Sand gazelle (buck)', 'Oryx (yearling)', 'Feral donkey (yearling)', 'Oryx calf (newborn)',
      'Camel calf (newborn)', 'Donkey foal (newborn)', 'Camel calf', 'Feral donkey foal', 'Oryx calf',
      'Sand gazelle (doe)']
FN.PICK['Sand gazelle (doe)'] = (6, 8)
def job(name):
    fp_rule.ESTIMATE_FEVERISH = True
    o = FN.job(name); o['estimate'] = True
    return o
if __name__ == '__main__':
    ON.sort(key=lambda n: -FN.F.MATCH[FN.F.R[n]['tier']][0])
    res = []
    with Pool(2) as p:
        for o in p.imap_unordered(job, ON):
            res.append(o); print(json.dumps(o), flush=True)
    json.dump(res, open('final2.json', 'w'), indent=1)
