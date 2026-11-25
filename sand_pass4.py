import json
from multiprocessing import Pool
import sand_pass2 as P2, sand_roster as SR, roster_final as F, footing, sand_tune2 as T
for n in ('Oryx (yearling)', 'Striped hyena (yearling)'):
    P2.rebase(n); F.R[n]['tier'] = 'Boss'
JOBS = [('Oryx (yearling)', range(0, 5), (0,)), ('Striped hyena (yearling)', range(0, 5), (0,))]
if __name__ == '__main__':
    with Pool(2) as p:
        res = list(p.imap_unordered(P2.tune, JOBS))
    json.dump(res, open('sand_pass4.json', 'w'), indent=1, ensure_ascii=False)
    for o in res:
        print(f"{o['name']} {o['knobs']} L{o['LST']} S{o['SST']} HP{o['HP']} {o['dmg']} sand={o['p']} firm={o['firm']} solo={o['solo']} death={o['death']} | {o['scan']}")
