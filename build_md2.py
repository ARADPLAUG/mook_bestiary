import json, re
out = open('bestiary_stage1.md').read()
D = json.load(open('final_roster.json'))
BY = {(o['name'], o['k']): o for o in json.load(open('beyond2.json'))}
BJ = {o['name']: o for o in json.load(open('beyond.json'))}
EX = {(o['name'], o['ST'], o['k']): o for o in json.load(open('extras.json'))}
pct = lambda x: f"{round(x * 100)}%"
def rep(old, new):
    global out
    k = out.count(old); assert k == 1, (k, old[:90]); out = out.replace(old, new)
def rng(vals): lo, hi = round(min(vals) * 100), round(max(vals) * 100); return f"{lo}–{hi}%"
T = lambda t: [o for o in D.values() if o['tier'] == t]

# --- how the tiers are set
rep("Bare-handed, at full health, open ground, no surprise.",
    "Bare-handed, at full health, open ground, no surprise. With FP 6 he gets four Feverish Defenses a fight (see below).")
rep("clumsy for its size (CO 5–7, the smaller the clumsier), unarmoured, frail (HP 3–5)",
    f"clumsy for its size (CO 5–7, the smaller the clumsier), unarmoured, frail (HP {min(o['HP'] for o in T('Weak'))}–{max(o['HP'] for o in T('Weak'))}, and as newborns quick to tire)")
stall = max(D.values(), key=lambda o: o['stall'])
rep("Calibrated by simulation, 2,000 fights per creature, under the campaign's rules: Martial Arts maneuvers, hit locations, Accumulated Wounds, Realistic Injury, Limiting Dodges, grappling (B370–371, MA121), and the Cowardice morale rule (check on the first hit that injures, and again below 1/3 HP). Fights still going after 200 rounds count as stalemates; none exceeded 1%.",
    "Calibrated by simulation, 1,500 fights per creature, under the campaign's rules: Martial Arts maneuvers, hit locations, Accumulated Wounds, Realistic Injury, Limiting Dodges, grappling (B370–371, MA121), the Cowardice morale rule (check on the first hit that injures, and again below 1/3 HP), and **Feverish Defense** (B357) on every active defence. Everyone, PC or animal, spends 1 FP for +2 on each defence roll, as long as that leaves them at or above 1/3 of their FP. The reference PC gets four of these a fight, an adult animal six to nine, and a newborn two. "
    "When a PC weighs a grab, he counts the allies free to pile on; and for each animal the PCs fight whichever way serves them better, expecting the animal's +2 or not. "
    f"Fights still going after 200 rounds count as stalemates; the most is {pct(stall['stall'])}, for the {stall['name'].split(' (')[0].lower()}.")

# --- roster table
order = [n for n in json.load(open('final_roster.json'))]
tiers = ['Weak', 'Standard', 'Elite', 'Apex', 'Boss']
import roster_final as F
rows = []
for n in F.NAMES:
    if n in D:
        o = D[n]; hides = n in F.SURPRISERS
        kind = 'hunts' if n in {'Desert monitor (young)', 'Jackal (young)', 'Desert wolf (young)', 'Caracal', 'Jackal (big male)', 'Cheetah'} else 'hides'
        rows.append(f"| {n} | {o['tier']} | {pct(o['p'])} | {pct(o.get('head', o['p']))} | {pct(o['solo'])} | {kind if hides else '—'} |")
pc = BY[('Crested porcupine', 16)]
rows.append(f"| Crested porcupine | Beyond | 8 PCs: {pct(BJ['Crested porcupine']['p8'])} | — | — | — |")
for n in ['Desert leopard (young)', 'Desert leopard', 'Erg lioness']:
    rows.append(f"| {n} | Beyond | \\~{round(BJ[n]['k50'])} PCs needed | — | {'<1%' if BJ[n]['solo'] < 0.005 or (BJ[n]['solo']<0.01 and BJ[n]['solo']>0) else pct(BJ[n]['solo'])} | hunts |")
tbl = "| Creature | Tier | Tier matchup | Head-on | Solo | Surprise |\n| --- | --- | --- | --- | --- | --- |\n" + "\n".join(rows)
out = re.sub(r"\| Creature \| Tier \| Tier matchup.*?\| Erg lioness \| Beyond \|[^\n]*", lambda m: tbl, out, count=1, flags=re.S)

yo, bo, cb = D['Ostrich (yearling)'], D['Ostrich (big male)'], D['Camel bull (in rut)']
rep("Big animals that resist pins (ostriches, the bull camel, the oryx bull) are beaten by injuring them until they run or drop, which is why rocks help against them and hurt against everything else.",
    f"Even the big animals that resist pins (the ostriches, the camel bull, the oryx bull) mostly end up pinned, because every extra grappler adds +4. Rocks help only against the big male ostrich ({pct(bo['rocks'])} against {pct(bo['p'])} bare-handed); against the yearling ostrich ({pct(yo['rocks'])} against {pct(yo['p'])}) and the camel bull ({pct(cb['rocks'])} against {pct(cb['p'])}) they cost the PCs, since the rock hand can't grapple.")

# --- stat block notes
rep("All creatures have Will 10, FP equal to HT, and no Parry.",
    "All creatures have Will 10 and no Parry. FP equals HT for adults and yearlings, but the young tire fast: newborns have HT 9 and FP 4, and months-old young HT 11 and FP 8. In a fight FP buys Feverish Defense, so a creature with more of it is harder to land a blow or a grab on.")

# --- tier intros
rep("alone, any one of these is nearly harmless (88–99%)", f"alone, any one of these is nearly harmless ({rng([o['solo'] for o in T('Weak')])})")
rep("one PC alone wins </text>", "one PC alone wins </text>") if False else None
rep("Two PCs beat one half the time, head-on; one PC alone wins 8–19%.", f"Two PCs beat one half the time, head-on; one PC alone wins {rng([o['solo'] for o in T('Elite')])}.")
ap = T('Apex')
rep("one PC alone wins 2–12%.", f"one PC alone wins {rng([o['solo'] for o in ap])}.")
rep("four PCs would beat them 79–97% of the time.", f"four PCs would beat them {rng([o['head'] for o in ap if 'head' in o])} of the time.")
rep("at least one PC dies in 9–82% of the eight-PC fights.", f"at least one PC dies in {rng([o['death'] for o in T('Boss')])} of the eight-PC fights.")

# --- description prose
rep("It's too big to pin easily, so the PCs win by hurting it until it runs. That's the one fight where rocks help (75%).",
    f"It's big enough to resist a pin, but four PCs piling on usually get there. Rocks don't help ({pct(yo['rocks'])} against {pct(yo['p'])} bare-handed).")
rep("Eight PCs can't pin him; they win (54%) only by hurting him until he runs. With rocks: 64%.",
    f"Eight PCs win {pct(bo['p'])}, mostly by piling on until they can pin him. With rocks: {pct(bo['rocks'])}.")
yl = BY[('Desert leopard (young)', 4)]
rep("It goes for the throat, and In the four-PC fight a PC dies 40% of the time. Head-on it would be Apex, but it hunts by ambush, and that takes about twelve PCs to break even.",
    f"It goes for the throat: in a four-PC fight a PC dies {pct(yl['death'])} of the time. Even head-on, four PCs win only {pct(yl['head'])}, and it hunts by ambush, which takes about twelve PCs to break even.")
rep("so it would take about 12, 16 and 18 PCs respectively to break even.",
    f"so it would take about {round(BJ['Desert leopard (young)']['k50'])}, {round(BJ['Desert leopard']['k50'])} and {round(BJ['Erg lioness']['k50'])} PCs respectively to break even.")

# --- beyond table
lm8, lm16, lb16 = EX[('Erg lioness', 21, 8)], EX[('Erg lioness', 21, 16)], EX[('Erg lioness', 26, 16)]
bl8, bl16 = EX[('Desert leopard', 18, 8)], EX[('Desert leopard', 18, 16)]
rep("| Animal | PC side's best odds |", "| Animal | PC side's odds (ambush counted for the cats) |")
rep("| Crested porcupine (any size) | 8 PCs: 24–25% · 16 PCs: 38% |", f"| Crested porcupine | 8 PCs: {pct(BJ['Crested porcupine']['p8'])} · 16 PCs: {pct(pc['p'])} |")
rep("| Erg lion, male (ST 21) | 8 PCs: 25% · 16 PCs: 66% |", f"| Erg lion, male (ST 21) | 8 PCs: {pct(lm8['p'])} · 16 PCs: {pct(lm16['p'])} |")
rep("| Erg lion, big male (ST 26) | 16 PCs: 7% |", f"| Erg lion, big male (ST 26) | 16 PCs: {pct(lb16['p'])} |")
rep("| Big leopard (ST 18) | 8 PCs: 8% · 16 PCs: 23% |", f"| Big leopard (ST 18) | 8 PCs: {pct(bl8['p'])} · 16 PCs: {pct(bl16['p'])} |")

# --- between tiers
rep("- **Young dabb lizard (ST 2):** below Weak. Its tail can't injure the PC, and a lone PC beats a pair 76% of the time.",
    "- **Young dabb lizard (ST 2):** too slippery for Weak. Feverish Defense makes it so hard to catch that the fights drag on, and a lone PC beats a pair only 7% of the time (one alone, 27%). Treat it as a nuisance to walk past.")
rep("- **Caracal kitten (ST 2):** between Elite and Apex; two PCs win 40%.", "- **Caracal kitten (ST 2):** between Elite and Apex; two PCs win 36% head-on.")
rep("- **Male lion:** a Boss only at ST 19 and CO 12, which would make him the lioness's twin. A grown male (ST 21+) is beyond Boss.",
    "- **Male lion:** even the lioness is beyond Boss, and a grown male (ST 21+) more so (see the table above).")

# --- running the trail
rep("So animals rarely run, except the young dabb and ostriches. Rocks (+1 damage) help only against animals too big to pin, because the rock hand can't grapple.",
    "So animals rarely run, except the young dabb and ostriches. Rocks (+1 damage) help only against the big male ostrich, because the rock hand can't grapple.")
jy = D['Jackal (young)']
rep("| Met head-on | 97% |", f"| Met head-on | {pct(jy['head'])} |")
rep("| It ambushes (surprise 73% of the time) | 47% |", f"| It ambushes (surprise {pct(jy['surprise'])} of the time) | {pct(jy['p'])} |")
rep("four PCs who would beat a young jackal 97% of the time head-on win only 47% if it ambushes them.",
    f"four PCs who would beat a young jackal {pct(jy['head'])} of the time head-on win only {pct(jy['p'])} if it ambushes them.")
open('bestiary_stage2.md', 'w').write(out); print('stage2 ok')
