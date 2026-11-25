"""Rebuild the bestiary markdown (rev 98 export) with the Feverish Defense retune."""
import json, re
src = open('bestiary_rev98.md').read()
D = json.load(open('final_roster.json'))
B = {o['name']: o for o in json.load(open('beyond2.json')) if o['k'] in (4, 8) or o['name'] == 'Crested porcupine'}
pct = lambda x: f"{round(x * 100)}%"
def dmg(d):
    n, a, t = d
    return f"{n}d{'' if a == 0 else ('+' if a > 0 else '−') + str(abs(a))} {t}"
out = src
def rep(old, new, count=1):
    global out
    k = out.count(old)
    assert k == count, (k, old[:80])
    out = out.replace(old, new)

# ---------- per-animal stat lines
secs = re.split(r'(?m)^(?=### )', out)
for i, s in enumerate(secs):
    m = re.match(r'### (.+)\n', s)
    if not m or m[1] not in D: continue
    o = D[m[1]]
    s = re.sub(r'(- \*\*ST\*\* )\d+', lambda q: q[1] + str(o['ST']), s, count=1)
    s = re.sub(r'(· \*\*HT\*\* )\d+', lambda q: q[1] + str(o['HT']), s, count=1)
    s = re.sub(r'(- \*\*HP\*\* )\d+', lambda q: q[1] + str(o['HP']), s, count=1)
    s = re.sub(r'(\*\* \d+: )\d+d(?:[−+]\d+)? (cr|cut|imp)', lambda q: q[1] + dmg(o['dmg']), s, count=1)
    secs[i] = s
out = ''.join(secs)

# ---------- per-animal result lines (replace or add after the Traits line)
d = D
def L(n): return d[n]
W = {
 'Oryx calf (newborn)': f"**Behaviour (IN 3):** reflex attacks, Committed Attacks, All-Out Defense below 1/3 HP. A lone PC beats a pair {pct(L('Oryx calf (newborn)')['p'])} of the time.",
 'Gazelle fawn (newborn)': f"It hides: counting how often a pair gets surprise ({pct(L('Gazelle fawn (newborn)')['surprise'])}), a lone PC beats them {pct(L('Gazelle fawn (newborn)')['p'])} of the time; head-on, {pct(L('Gazelle fawn (newborn)')['head'])}. Tiny and hard to hit, so {pct(L('Gazelle fawn (newborn)')['stall'])} of fights stall.",
 'Goat kid (newborn, strayed)': f"A lone PC beats a pair {pct(L('Goat kid (newborn, strayed)')['p'])} of the time.",
 'Houbara bustard': f"**Behaviour (IN 2):** retaliates against its last attacker. It hides: counting how often a pair gets surprise ({pct(L('Houbara bustard')['surprise'])}), a lone PC beats the pair {pct(L('Houbara bustard')['p'])} of the time; head-on, {pct(L('Houbara bustard')['head'])}. A real houbara is closer to SM −3, but at that size it's too hard to hit to be Weak.",
 'Camel calf (newborn)': f"The softest Weak entry: a lone PC beats a pair {pct(L('Camel calf (newborn)')['p'])} of the time.",
 'Donkey foal (newborn)': f"A lone PC beats a pair {pct(L('Donkey foal (newborn)')['p'])} of the time.",
 'Dabb lizard': f"**Behaviour (IN 1):** sticks to one target with plain attacks. It hides: counting how often it gets surprise ({pct(L('Dabb lizard')['surprise'])}), the PC wins {pct(L('Dabb lizard')['p'])}; head-on, {pct(L('Dabb lizard')['head'])}. The Egyptian dabb is bigger and slower.",
 'Egyptian dabb': f"It hides: counting how often it gets surprise ({pct(L('Egyptian dabb')['surprise'])}), the PC wins {pct(L('Egyptian dabb')['p'])}; head-on, {pct(L('Egyptian dabb')['head'])}.",
 'Camel calf': f"**Behaviour (IN 3):** reflex attacks, Committed Attacks, All-Out Defense below 1/3 HP. PC wins {pct(L('Camel calf')['p'])}, by pinning it or hurting it until it runs. Its size gives it +3 against pins.",
 'Feral donkey foal': f"**Behaviour (IN 3):** reflex attacks, Committed Attacks, All-Out Defense below 1/3 HP. PC wins {pct(L('Feral donkey foal')['p'])}.",
 'Oryx calf': f"PC wins {pct(L('Oryx calf')['p'])}.",
 'Sand gazelle (doe)': f"PC wins {pct(L('Sand gazelle (doe)')['p'])}. A step: one more point of either ST and the PC wins about 40%.",
 'Ostrich chick': f"It flattens itself to hide: counting how often it gets surprise ({pct(L('Ostrich chick')['surprise'])}), two PCs win {pct(L('Ostrich chick')['p'])}; head-on, {pct(L('Ostrich chick')['head'])}.",
 'Sand gazelle (buck)': f"**Behaviour (IN 3):** reflex attacks, Committed Attacks, All-Out Defense below 1/3 HP. Two PCs win {pct(L('Sand gazelle (buck)')['p'])}; one PC alone wins {pct(L('Sand gazelle (buck)')['solo'])}.",
 'Striped hyena (yearling)': f"Two PCs win {pct(L('Striped hyena (yearling)')['p'])}; one PC alone wins {pct(L('Striped hyena (yearling)')['solo'])}.",
 'Honey badger (young)': f"Two PCs win {pct(L('Honey badger (young)')['p'])}; one PC alone wins {pct(L('Honey badger (young)')['solo'])}.",
 'Oryx (yearling)': f"**Behaviour (IN 3):** reflex attacks, Committed Attacks, All-Out Defense below 1/3 HP. Two PCs win {pct(L('Oryx (yearling)')['p'])}; one PC alone wins {pct(L('Oryx (yearling)')['solo'])}.",
 'Feral donkey (yearling)': f"Two PCs win {pct(L('Feral donkey (yearling)')['p'])}; one PC alone wins {pct(L('Feral donkey (yearling)')['solo'])}.",
 'Ostrich (yearling)': f"Four PCs win {pct(L('Ostrich (yearling)')['p'])}; in the four-PC fight a PC dies {pct(L('Ostrich (yearling)')['death'])} of the time.",
 'Striped hyena': f"Four PCs win {pct(L('Striped hyena')['p'])}; in the four-PC fight a PC dies {pct(L('Striped hyena')['death'])} of the time.",
 'Honey badger': f"Four PCs win {pct(L('Honey badger')['p'])}, with Flexibility included: it slips holds often, and only a crowd keeps it pinned.",
 'Desert monitor (young)': f"**Behaviour (IN 2):** retaliates against its last attacker; All-Out on a downed foe. Ambush tier: four PCs win {pct(L('Desert monitor (young)')['p'])} across its ambushes (it gets surprise {pct(L('Desert monitor (young)')['surprise'])}); head-on they'd win {pct(L('Desert monitor (young)')['head'])}.",
 'Jackal (young)': f"**Behaviour (IN 4):** quickest kill (Deceptive Attacks, extra effort, legs and neck); pairs focus one target. Ambush tier: four PCs win {pct(L('Jackal (young)')['p'])} across its ambushes (surprise {pct(L('Jackal (young)')['surprise'])}); head-on they'd win {pct(L('Jackal (young)')['head'])}. Its size barely matters: the ambush is the danger.",
 'Desert wolf (young)': f"Ambush tier: four PCs win {pct(L('Desert wolf (young)')['p'])} across its ambushes (surprise {pct(L('Desert wolf (young)')['surprise'])}); head-on they'd win {pct(L('Desert wolf (young)')['head'])}.",
 'Ostrich (big male)': f"Eight PCs win {pct(L('Ostrich (big male)')['p'])}; in the eight-PC fight a PC dies {pct(L('Ostrich (big male)')['death'])} of the time.",
 'Camel bull (in rut)': f"{pct(L('Camel bull (in rut)')['p'])}; in the eight-PC fight a PC dies {pct(L('Camel bull (in rut)')['death'])} of the time.",
 'Oryx bull': f"{pct(L('Oryx bull')['p'])}; in the eight-PC fight a PC dies {pct(L('Oryx bull')['death'])} of the time. The horns' reach isn't modelled; at the table it should strike first.",
 'Cheetah': f"A lean female. Ambush tier: eight PCs win {pct(L('Cheetah')['p'])} across her ambushes (surprise {pct(L('Cheetah')['surprise'])}); head-on they'd win {pct(L('Cheetah')['head'])}. A PC dies in {pct(L('Cheetah')['death'])} of these fights.",
 'Caracal': f"**Behaviour (IN 3):** reflex attacks, Committed Attacks, All-Out Defense below 1/3 HP. Ambush tier: eight PCs win {pct(L('Caracal')['p'])} across its ambushes (surprise {pct(L('Caracal')['surprise'])}); head-on they'd win {pct(L('Caracal')['head'])}.",
 'Jackal (big male)': f"Ambush tier: eight PCs win {pct(L('Jackal (big male)')['p'])} across its ambushes (surprise {pct(L('Jackal (big male)')['surprise'])}); head-on they'd win {pct(L('Jackal (big male)')['head'])}. A PC dies in {pct(L('Jackal (big male)')['death'])} of these fights.",
}
secs = re.split(r'(?m)^(?=### )', out)
for i, s in enumerate(secs):
    m = re.match(r'### (.+)\n', s)
    if not m or m[1] not in W: continue
    lines = s.split('\n')
    ti = next(j for j, l in enumerate(lines) if l.startswith('- **Traits:**'))
    nxt = lines[ti + 1] if ti + 1 < len(lines) else ''
    new = '- ' + W[m[1]]
    if nxt.startswith('- ') and not nxt.startswith('- **Other') and not nxt.startswith('- **Skills') and not nxt.startswith('- **Spines'):
        lines[ti + 1] = new
    else:
        lines.insert(ti + 1, new)
    secs[i] = '\n'.join(lines)
out = ''.join(secs)
open('bestiary_stage1.md', 'w').write(out)
print('stage1 ok')
