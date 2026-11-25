import json
import final2 as F2
off = {o['name']: o for o in json.load(open('final.json'))}
on = {o['name']: o for o in json.load(open('final2.json'))}
D = {}
for n in off:
    D[n] = on[n] if n in on else off[n]
doe = {"name": "Sand gazelle (doe)", "tier": "Standard", "HT": 11, "FP": 11, "ST": 8, "HP": 8, "dmg": [1, -3, "cr"], "p": 0.415, "surprise": 0.0, "death": 0.0, "stall": 0.0, "pins": 0.41, "solo": 0.378, "estimate": True}
D['Sand gazelle (doe)'] = doe
json.dump(D, open('final_roster.json', 'w'), indent=1)
for n, o in D.items():
    print(f"{n[:26]:26} {o['tier'][:4]} ST{o['ST']} HT{o['HT']} FP{o['FP']} HP{o['HP']} {o['dmg']} p={o['p']} head={o.get('head','-')} solo={o['solo']} death={o['death']} est={o.get('estimate', False)}")
