"""Beyond-Boss animals under the Feverish Defense rule: porcupine at 8 PCs, cats' PCs needed (ambush)."""
import json, random, math
from multiprocessing import Pool
import roster_final as F
import gurps_grap as GG
import fp_rule  # noqa
def job(name):
    random.seed(hash(name) % 10**5)
    if name not in F.SURPRISERS:
        w = GG.run([GG.pc6()] * 8, [F.mk(name)], n=800, max_rounds=200)['win_a']
        return dict(name=name, p8=round(w, 3))
    ks, ws = [], []
    for k in (8, 12, 16, 20, 24, 32):
        w = GG.run([GG.pc6()] * k, [F.mk(name)], n=300, max_rounds=200, ambush='B')['win_a']
        ks.append(k); ws.append(round(w, 2))
        if w >= 0.6: break
    k50 = None
    for i in range(1, len(ks)):
        if ws[i - 1] < 0.5 <= ws[i]:
            k50 = ks[i - 1] + (0.5 - ws[i - 1]) / (ws[i] - ws[i - 1]) * (ks[i] - ks[i - 1]); break
    solo = GG.run([GG.pc6()], [F.mk(name)], n=400, max_rounds=200)['win_a']
    return dict(name=name, ladder=list(zip(ks, ws)), k50=k50, solo=round(solo, 3))
if __name__ == '__main__':
    with Pool(2) as p:
        res = list(p.imap_unordered(job, [n for n in F.NAMES if F.R[n]['tier'] == 'Beyond']))
    for r in res: print(json.dumps(r))
    json.dump(res, open('beyond.json', 'w'), indent=1)
