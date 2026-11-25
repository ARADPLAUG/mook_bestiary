import json, re
mb = json.load(open('mdblocks118.json')); orig = list(mb)
exec(open('flank_doc.py').read().split('# ---- stat changes')[0].split("mb = json.load(open('mdblocks117.json')); orig = list(mb)")[1])
P = lambda key: [i for i, m in enumerate(mb) if key in m][0]
stats('Nubian ibex (yearling)', Lifting_ST=(8, 9), HP=(8, 10))
stats('Feral donkey (yearling)', HP=(12, 11))
stats('Ostrich chick', Lifting_ST=(3, 5), Striking_ST=(5, 7), HP=(4, 6)); atk('Ostrich chick', '10: 1d−2 cut', '10: 1d−1 cut')
R = {
 'Gazelle fawn (newborn)': "It hides: counting how often a pair gets surprise (57%), a lone PC beats them 53% of the time on sand; head-on, 56%. On firm ground, 54%.",
 'Oryx calf (weeks old)': "A lone PC beats a pair 45% of the time on sand (16% on firm ground); one alone, 87%.",
 'Goat kid (weaned, strayed)': "A lone PC beats a pair 46% of the time on sand (21% on firm ground); one alone, 84%.",
 'Lamb (weaned, strayed)': "A lone PC beats a pair 50% of the time on sand (17% on firm ground); one alone, 83%.",
 'Camel calf (newborn)': "A lone PC beats a pair 49% of the time on sand (90% on firm ground); one alone, 95%.",
 'Donkey foal (weeks old)': "A lone PC beats a pair 51% of the time on sand (18% on firm ground); one alone, 86%.",
 'Feral donkey (yearling)': "On sand two PCs win 48% (70% on firm ground); one PC alone wins 13%.",
 'Sand gazelle (doe)': "On sand two PCs win 53% (85% on firm ground); one PC alone wins 19%.",
 'Nubian ibex (yearling)': "On sand two PCs win 57% (73% on firm ground); one PC alone wins 20%. The odds sit at a cliff: one size up and the PCs win only 15%.",
 'Feral dog': "On sand two PCs win 46% (82% on firm ground); one PC alone wins 16%.",
 'Lappet-faced vulture': "On sand two PCs win 54% (63% on firm ground); one PC alone wins 20%.",
 "Ram (herder's, fat-tailed)": "On sand two PCs win 50% (67% on firm ground); one PC alone wins 25%.",
 'Desert monitor (young)': "Ambush tier: on sand four PCs win 46% across its ambushes (surprise 55%); head-on they'd win 72%. On firm ground, 66%.",
 'Ostrich chick': "It flattens itself to hide: counting how often it gets surprise (17%), four PCs win 48% on sand; head-on, 57%. On firm ground, 80%. In the four-PC fight a PC dies 8% of the time.",
 'Sand gazelle (buck)': "On sand four PCs win 54% (91% on firm ground); one PC alone wins 4%.",
 'Striped hyena (yearling)': "On sand four PCs win 52% (81% on firm ground); one PC alone wins 4%. In the four-PC fight a PC dies 13% of the time.",
 'Honey badger (young)': "On sand four PCs win 52% (90% on firm ground); one PC alone wins 6%.",
 'Honey badger': "On sand four PCs win 50% (92% on firm ground); one PC alone wins 7%. Flexibility is included: it slips holds often, and only a crowd keeps it pinned.",
}
for n, t in R.items(): set_result(n, t)
mb[P('**Flanking.**')] = "**Flanking.** Foes with CH 3+ spread round whoever they fight, and he turns to keep as many as he can in front, with an empty hex at his back. Two foes stand opposite each other, so one is always at his side, where he defends at −2; three to five put two at his sides; with six or more every hex is taken, so the rest are behind him, where he has no defense and can't retreat. Turning to face another foe costs a step, and the foes step round again, so this holds each second. It works both ways: a Weak pair flanks a lone PC (all but the CH 2 gazelle fawns), and from Elite up the PCs flank the animal. The simulation lets every PC act each second however many there are, so at 16–32 PCs (Beyond) it overstates what the crowd can do."
sub(P('**Grappling is how the PCs win.**'), 'The adult striped hyena (40%), the cheetah (58%) and the ostrich chick (58%) sit', 'The adult striped hyena (40%), the cheetah (58%) and the Nubian ibex (57%) sit')
w = P("One PC beats a pair half the time on sand")
sub(w, 'alone, any one of these is nearly harmless (75–95%).', 'alone, any one of these is nearly harmless (73–95%). The pair flank him, so one is always at his side.')
sub(w, '(the PC wins 17–21%)', '(the PC wins 16–21%)')
e = P('Two PCs beat one half the time on sand')
sub(e, 'one PC alone wins 14–26%.', 'one PC alone wins 13–25%.')
sub(e, 'it down and pin it.', 'it down and pin it; one of them is always at its side.')
sub(e, 'easier (62–82%).', 'easier (63–85%).')
a = P('Four PCs beat one half')
sub(a, 'one PC alone wins 4–12%', 'one PC alone wins 4–15%')
sub(a, 'four PCs would beat them 64–70% of the time. The fourth PC works round to the animal\'s side.', 'four PCs would beat them 57–72% of the time. Two of the four PCs work round to the animal\'s sides.')
sub(P('**Bosses kill.**'), "Against Elite animals a PC dies in 0–3% of fights.", "Against Elite animals a PC dies in 0–2% of fights.")
RT = '| Creature | Tier | Sand |'
def rowsub(key, start, new):
    i = P(key); lines = mb[i].split('\n'); hit = [j for j, l in enumerate(lines) if l.startswith(start)]
    assert len(hit) == 1, (start, hit); lines[hit[0]] = new; mb[i] = '\n'.join(lines)
for start, new in [
 ('| Gazelle fawn (newborn) | Weak |', '| Gazelle fawn (newborn) | Weak | 53% | 54% | 56% | 73% | — | hides 57% |'),
 ('| Oryx calf (weeks old) | Weak |', '| Oryx calf (weeks old) | Weak | 45% | 16% | 45% | 87% | — | — |'),
 ('| Goat kid (weaned, strayed) | Weak |', '| Goat kid (weaned, strayed) | Weak | 46% | 21% | 46% | 84% | — | — |'),
 ('| Lamb (weaned, strayed) | Weak |', '| Lamb (weaned, strayed) | Weak | 50% | 17% | 50% | 83% | — | — |'),
 ('| Camel calf (newborn) | Weak |', '| Camel calf (newborn) | Weak | 49% | 90% | 49% | 95% | Adaptation | — |'),
 ('| Donkey foal (weeks old) | Weak |', '| Donkey foal (weeks old) | Weak | 51% | 18% | 51% | 86% | — | — |'),
 ('| Feral donkey (yearling) | Elite |', '| Feral donkey (yearling) | Elite | 48% | 70% | 48% | 13% | — | — |'),
 ('| Sand gazelle (doe) | Elite |', '| Sand gazelle (doe) | Elite | 53% | 85% | 53% | 19% | Adaptation | — |'),
 ('| Nubian ibex (yearling) | Elite |', '| Nubian ibex (yearling) | Elite | 57% | 73% | 57% | 20% | — | — |'),
 ('| Feral dog | Elite |', '| Feral dog | Elite | 46% | 82% | 46% | 16% | — | — |'),
 ('| Lappet-faced vulture | Elite |', '| Lappet-faced vulture | Elite | 54% | 63% | 54% | 20% | — | — |'),
 ("| Ram (herder's, fat-tailed) | Elite |", "| Ram (herder's, fat-tailed) | Elite | 50% | 67% | 50% | 25% | — | — |"),
 ('| Desert monitor (young) | Apex |', '| Desert monitor (young) | Apex | 46% | 66% | 72% | 15% | Adaptation | hunts 55% |'),
 ('| Ostrich chick | Apex |', '| Ostrich chick | Apex | 48% | 80% | 57% | 6% | Adaptation | hides 17% |'),
 ('| Sand gazelle (buck) | Apex |', '| Sand gazelle (buck) | Apex | 54% | 91% | 54% | 4% | Adaptation | — |'),
 ('| Striped hyena (yearling) | Apex |', '| Striped hyena (yearling) | Apex | 52% | 81% | 52% | 4% | — | — |'),
 ('| Honey badger (young) | Apex |', '| Honey badger (young) | Apex | 52% | 90% | 52% | 6% | — | — |'),
 ('| Honey badger | Apex |', '| Honey badger | Apex | 50% | 92% | 50% | 7% | — | — |')]:
    rowsub(RT, start, new)
AT = '| Animal | Hunts or hides |'
for start, new in [
 ('| Gazelle fawn (newborn) |', '| Gazelle fawn (newborn) | hides | 9 | 1 vs 2 | 57% | 53% | 56% | Weak | 0% |'),
 ('| Ostrich chick |', '| Ostrich chick | hides | 6 | 4 | 17% | 48% | 57% | Apex | 8% |'),
 ('| Desert monitor (young) |', '| Desert monitor (young) | hunts | 10 | 4 | 55% | 46% | 72% | Apex | 1% |')]:
    rowsub(AT, start, new)
blocks = json.load(open('blocks118.json'))['blocks']
full = lambda i: i if i.startswith('m9') else 'm9tegqpr56c' + i
ch = [k for k in range(len(mb)) if mb[k] != orig[k]]
ops = [{"op": "replace", "target": {"kind": "blocks", "ids": [full(blocks[k][1])]}, "ifHash": blocks[k][2], "ifRev": 118,
        "with": {"as": "markdown", "from": {"kind": "inline", "content": mb[k]}}} for k in ch]
json.dump(mb, open('mdblocks118_new.json', 'w'))
print(len(ch)); print(json.dumps({"ops": ops}, ensure_ascii=False))
