import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__)); _ROOT = _os.path.dirname(_HERE)
import sys; sys.path.insert(0, _ROOT); sys.path.insert(0, _HERE)
import roster2 as R2, level1 as L, play_model as P, gurps_grap as GG, random, collections
n='Addax calf (hours old)'; d=dict(R2.R[n], IN=2, skill=3, CO=3); L.register({n:d}); P.setup([n]); random.seed(5)
c=collections.Counter(); shown=0
for i in range(1500):
    tr=[]
    r=GG.fight([GG.pc6('bare')],[P.tmpl(n)],ambush=None,max_rounds=200,trace=tr)
    pc=[x for x in GG.CUR if x.side==0][0]; an=[x for x in GG.CUR if x.side==1][0]
    if r['winner']!=0:
        c[(r['winner'], pc.hp<=0, getattr(pc,'fp',None) is not None and pc.fp<=0, pc.dead)]+=1
        if shown<2:
            shown+=1; print('rounds',r['rounds'],'pc hp',pc.hp,'fp',getattr(pc,'fp',None),'an hp',an.hp, 'pc wounds',pc.wounds[:8]); print(tr[:30])
print(c)
