import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import level1 as L, draft2, play_model as P, gurps_grap as GG, random, collections
def probe(names, n=400):
    P.setup(names); random.seed(1); c=collections.Counter(); pcpunch=[]
    for _ in range(n):
        r = GG.fight([GG.pc6('bare')], [P.tmpl(x) for x in names], ambush=None, max_rounds=200)
        pc=[x for x in GG.CUR if x.side==0][0]; an=[x for x in GG.CUR if x.side==1]
        c['win' if r['winner']==0 else 'loss' if r['winner']==1 else 'stall']+=1
        if r['winner']==0: c['by_flee' if all(x.fled for x in an if x.out) else 'by_beat']+=1
        if r['winner']==1: c['pc_dead' if pc.dead else 'pc_out']+=1
    return dict(c)
for n in sys.argv[1:]: print(n, probe([n]))
