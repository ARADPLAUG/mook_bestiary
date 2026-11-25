import json, re
out = open('bestiary_stage2.md').read()
D = json.load(open('final_roster.json'))
BY = {(o['name'], o['k']): o for o in json.load(open('beyond2.json'))}
BJ = {o['name']: o for o in json.load(open('beyond.json'))}
import roster_final as F
pct = lambda x: f"{round(x * 100)}%"
def rep(old, new):
    global out
    k = out.count(old); assert k == 1, (k, old[:90]); out = out.replace(old, new)
def rng(vals): return f"{round(min(vals)*100)}–{round(max(vals)*100)}%"
H = ['Desert monitor (young)', 'Jackal (young)', 'Desert wolf (young)', 'Caracal', 'Jackal (big male)', 'Cheetah']
ps = [(D[n]['p'] - (1 - D[n]['surprise']) * D[n]['head']) / D[n]['surprise'] for n in H]
rep("One that succeeds is nearly always lost, since PCs who are totally surprised win 0–6% of the time.",
    f"One that succeeds is a much worse fight: totally surprised PCs still win {rng(ps)} of the time against the Apex and Boss hunters, but almost never against the leopards and the lioness.")
MATCHS = {'Weak': '1 vs 2', 'Standard': '1', 'Elite': '2', 'Apex': '4', 'Boss': '8'}
rows = []
for n in ['Gazelle fawn (newborn)', 'Houbara bustard', 'Dabb lizard', 'Egyptian dabb', 'Ostrich chick'] + H[:3] + ['Caracal', 'Jackal (big male)', 'Cheetah']:
    o = D[n]
    rows.append(f"| {n} | {'hunts' if n in H else 'hides'} | {F.STILL[n]} | {MATCHS[o['tier']]} | {pct(o['surprise'])} | {pct(o['p'])} | {pct(o['head'])} | {o['tier']} | {pct(o['death'])} |")
for n, k in [('Desert leopard (young)', 4), ('Desert leopard', 8), ('Erg lioness', 8)]:
    o = BY[(n, k)]
    rows.append(f"| {n} | hunts | {F.STILL[n]} | {k} | {pct(o['surprise'])} | {'<1%' if o['p'] < 0.005 or (0 < o['p'] < 0.01) else pct(o['p'])} | {pct(o['head'])} | Beyond (\\~{round(BJ[n]['k50'])} PCs) | {pct(o['death'])} |")
hdr = "| Animal | Hunts or hides | Stealth lying still | PCs | Gets surprise | PCs win (surprise counted) | Head-on | Tier | A PC dies |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
out = re.sub(r"\| Animal \| Hunts or hides \|.*?\| Erg lioness \| hunts \|[^\n]*", lambda m: hdr + "\n".join(rows), out, count=1, flags=re.S)
E = [D[n]['death'] for n in D if D[n]['tier'] == 'Elite']
A = {n: D[n]['death'] for n in D if D[n]['tier'] == 'Apex'}
Bz = [D[n]['death'] for n in D if D[n]['tier'] == 'Boss']
killer = max(A, key=A.get).split(' (')[0].lower()
rep("**Bosses kill.** Against Elite animals a PC dies in 0–3% of fights. In the Apex fights it's 4–40% (the young leopard is the killer), and in the Boss fights 57–90%.",
    f"**Bosses kill.** Against Elite animals a PC dies in {rng(E)} of fights. In the Apex fights it's {rng(A.values())} (the yearling ostrich is the killer), and in the Boss fights {rng(Bz)}.")
rep("Every number assumes full HP and FP.", "Every number assumes full HP and FP; a party that has already spent FP on Feverish Defense in an earlier fight is weaker than its tier says.")
open('bestiary_new.md', 'w').write(out); print('stage3 ok')
