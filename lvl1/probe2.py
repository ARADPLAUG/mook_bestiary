import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import roster2 as R2, level1 as L, play_model as P, gurps_grap as GG, random, collections
def probe(n, ch={}, N=600):
    d = dict(R2.R[n], **ch); L.register({n: d}); P.setup([n]); random.seed(3); c = collections.Counter(); rr = []
    for _ in range(N):
        r = GG.fight([GG.pc6('bare')], [P.tmpl(n)], ambush=None, max_rounds=200)
        an = [x for x in GG.CUR if x.side == 1][0]
        k = 'win' if r['winner'] == 0 else 'loss' if r['winner'] == 1 else 'stall'; c[k] += 1
        if k == 'win': c['fled' if an.fled else 'beat'] += 1
        rr.append(r['rounds'])
    print(n, dict(c), 'mean rounds', sum(rr) / N)
probe('Addax calf (hours old)', dict(skill=3, CO=3, HP=1))
probe('Addax calf (newborn)')
