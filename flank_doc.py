import json, re
mb = json.load(open('mdblocks117.json')); orig = list(mb)
def idx_head(name):
    return [i for i, m in enumerate(mb) if m.strip() == f'### {name}'][0]
def stat_idx(name):
    i = idx_head(name)
    while not mb[i].startswith('- **Lifting ST**'): i += 1
    return i
def desc_idx(name):
    i = idx_head(name) + 2               # heading, quote, description
    assert not mb[i].startswith(('>', '-', '*')), (name, mb[i][:40])
    return i
def sub(i, old, new):
    assert old in mb[i], (i, old); mb[i] = mb[i].replace(old, new)
def set_result(name, text):
    i = stat_idx(name); lines = mb[i].split('\n')
    k = [j for j, l in enumerate(lines) if l.startswith('- **Traits:**')][0] + 1
    if lines[k].startswith('- **Spines'): k += 1
    old = lines[k]
    m = re.match(r'^- (\*\*Behaviour \(IN \d\):\*\* .*?\.)(?: |$)', old)
    lines[k] = '- ' + ((m.group(1) + ' ') if m else '') + text
    mb[i] = '\n'.join(lines)
def stats(name, **kv):
    i = stat_idx(name)
    for lab, (a, b) in kv.items():
        lab = lab.replace('_', ' ')
        sub(i, f'**{lab}** {a} ', f'**{lab}** {b} ') if f'**{lab}** {a} ' in mb[i] else sub(i, f'**{lab}** {a}\n', f'**{lab}** {b}\n')
def atk(name, old, new): sub(stat_idx(name), old, new)

# ---- stat changes
stats('Desert monitor (young)', Striking_ST=(5, 6))
stats('Jackal (young)', Lifting_ST=(7, 6), HP=(6, 5))
stats('Ostrich (yearling)', Lifting_ST=(13, 14), Striking_ST=(15, 17), HP=(15, 16)); atk('Ostrich (yearling)', '12: 1d+3 cut', '12: 2d cut')
stats('Oryx (yearling)', Lifting_ST=(10, 11), Striking_ST=(12, 13), HP=(9, 8)); atk('Oryx (yearling)', '11: 1d−1 imp', '11: 1d imp')
# ---- result lines
R = {
 'Desert monitor (young)': "Ambush tier: on sand four PCs win 47% across its ambushes (surprise 57%); head-on they'd win 70%. On firm ground, 66%.",
 'Ostrich chick': "It flattens itself to hide: counting how often it gets surprise (16%), four PCs win 58% on sand; head-on, 64%. On firm ground, 84%.",
 'Sand gazelle (buck)': "On sand four PCs win 51% (88% on firm ground); one PC alone wins 5%.",
 'Striped hyena (yearling)': "On sand four PCs win 49% (79% on firm ground); one PC alone wins 4%. In the four-PC fight a PC dies 13% of the time.",
 'Honey badger (young)': "On sand four PCs win 54% (89% on firm ground); one PC alone wins 7%.",
 'Honey badger': "On sand four PCs win 52% (90% on firm ground); one PC alone wins 8%. Flexibility is included: it slips holds often, and only a crowd keeps it pinned.",
 'Jackal (young)': "Ambush tier: on sand eight PCs win 48% across its ambushes (surprise 66%); head-on they'd win 78%. On firm ground, 84%. In the eight-PC fight a PC dies 17% of the time. Its size barely matters: the ambush is the danger.",
 'Desert wolf (young)': "Ambush tier: on sand eight PCs win 50% across its ambushes (surprise 66%); head-on they'd win 73%. On firm ground, 81%. In the eight-PC fight a PC dies 16% of the time.",
 'Ostrich (yearling)': "On sand eight PCs win 55% (over 99% on firm ground), 66% with rocks; one PC alone wins 1%. In the eight-PC fight a PC dies 70% of the time.",
 'Striped hyena': "On sand eight PCs win 40% (93% on firm ground); one PC alone wins 1%. In the eight-PC fight a PC dies 29% of the time. The odds sit between two cliffs: a point less of Lifting ST and the PCs win most fights; a bite weaker than the yearling's (Striking ST 6) would bring them to about 50%.",
 'Cheetah': "Ambush tier: on sand eight PCs win 58% across its ambushes (surprise 90%); head-on they'd win 93%. On firm ground, 74%. In the eight-PC fight a PC dies 15% of the time. A lean female. A point more of Striking ST (bite 1d−2) and the PCs' odds drop well below half.",
 'Oryx (yearling)': "On sand eight PCs win 53% (98% on firm ground); one PC alone wins less than 1%. In the eight-PC fight a PC dies 59% of the time. The horns' reach isn't modelled; at the table it should strike first.",
 'Ostrich (big male)': "On sand it takes about 32 PCs to break even (eight PCs: 18%; 24: 45%), and a PC dies in nearly every fight. On firm ground eight PCs win 78%.",
 'Camel bull (in rut)': "On sand even 32 PCs win only 8% (eight PCs: 4%). On firm ground eight PCs win 57%, and a PC dies 62% of the time.",
 'Oryx bull': "On sand even 32 PCs win only 39% (eight PCs: 5%). On firm ground eight PCs win 67%, and a PC dies 66% of the time. The horns' reach isn't modelled; at the table it should strike first.",
 'Caracal': "On sand it takes about 11 PCs to break even across its ambushes: eight win 30% (surprise 97%; head-on, 58%) and twelve 66%. On firm ground eight PCs win 47%.",
 'Jackal (big male)': "On sand it takes about 11 PCs to break even across its ambushes: eight win 26% (surprise 82%; head-on, 60%) and twelve 56%; a PC dies in 43% of the eight-PC fights. On firm ground eight PCs win 53%.",
 'Crested porcupine': "On sand eight PCs win 34%, twelve 46% and sixteen 54%, and more PCs don't help beyond that; a PC dies in 57% of the eight-PC fights. On firm ground eight PCs win 24%.",
 'Desert leopard (young)': "On sand it takes about 20 PCs to break even across its ambushes (four PCs: <1%, surprise 99%; sixteen: 40%; 24: 60%). On firm ground eight PCs win 4%.",
 'Desert leopard': "On sand even 32 PCs win only 18% across its ambushes (surprise 100%); head-on, eight PCs win 4%. On firm ground eight PCs win less than 1%.",
 'Erg lioness': "On sand even 32 PCs win only 26% across her ambushes (surprise 91%); head-on, eight PCs win 4%. On firm ground eight PCs win 1%.",
}
for n, t in R.items(): set_result(n, t)
# ---- descriptions
sub(desc_idx('Ostrich (yearling)'), 'Rocks barely help (53% against 51% bare-handed).', 'Rocks help (66% against 55% bare-handed).')
sub(desc_idx('Ostrich (big male)'), 'On firm ground eight PCs win 54%, mostly by piling on until they can pin him (61% with rocks). On loose sand, which he runs over and the PCs flounder in, no crowd gets there.',
    'On firm ground eight PCs usually win (78%), piling on from every side until they can pin him. On loose sand, which he runs over and the PCs flounder in, it takes about 32.')
sub(desc_idx('Desert leopard (young)'), 'in a four-PC fight a PC dies 62% of the time. Even head-on, four PCs win only 7% on sand, and it hunts by ambush, which takes about 23 PCs to break even there.',
    'in a four-PC fight a PC dies 60% of the time. Even head-on, four PCs win only 7% on sand, and it hunts by ambush, which takes about 20 PCs to break even there.')
# ---- prose
P = lambda key: [i for i, m in enumerate(mb) if key in m][0]
sub(P('Calibrated by simulation'), 'grappling (B370–371, MA121),', 'grappling (B370–371, MA121), flanking (see Stat block notes),')
sub(P('**Grappling is how the PCs win.**'), "Rocks barely matter: against the yearling ostrich they lift eight PCs from 51% to 53%, since the rock hand can't grapple.",
    "Rocks help only against the yearling ostrich, lifting eight PCs from 55% to 66%; elsewhere the hand is better used to grapple.")
sub(P('**Grappling is how the PCs win.**'), 'The adult striped hyena (40%) and the cheetah (58%) sit', 'The adult striped hyena (40%), the cheetah (58%) and the ostrich chick (58%) sit')
i = P('**Partial DR.**')
mb.insert(i + 1, "**Flanking.** A lone animal facing several PCs keeps three of them in its front hexes and the empty hex at its back. A fourth and fifth PC take its side hexes, where it defends at −2; a sixth or more come from behind, where it has no defense, and with every hex around it taken it can't retreat. Turning to face another PC costs it a step, and the PCs simply step round again, so the picture holds each second. Only fighters with CH 3+ work round to a flank. It matters from Apex up (four PCs or more); the Weak pairs can't flank a PC on open ground, since he keeps them both in front. The simulation lets every PC act each second however many there are, so at 16–32 PCs (Beyond) it overstates what the crowd can do.")
NEW_AT = i + 1
sub(P('Four PCs beat one half'), 'one PC alone wins 4–12%', 'one PC alone wins 4–12%')
sub(P('Four PCs beat one half'), 'four PCs would beat them 66–69% of the time.', 'four PCs would beat them 64–70% of the time. The fourth PC works round to the animal\'s side.')
sub(P('Eight PCs beat one half'), '(head-on, eight PCs win 75–91%). These kill: at least one PC dies in 14–70% of the eight-PC fights.',
    '(head-on, eight PCs win 73–93%). Eight PCs surround the animal, with two at its sides and three behind it. These kill: at least one PC dies in 15–70% of the eight-PC fights.')
mb[P('These beat any reasonable group')] = "These beat any reasonable group of reference PCs on sand. Five of them (the big male ostrich, the camel bull, the oryx bull, the caracal and the big male jackal) were Bosses on firm ground; loose sand hobbles the PCs, and all of those but the caracal are adapted to it. The caracal and the big male jackal break even at about 11 PCs, the porcupine at about 14, the young leopard at about 20 and the big male ostrich at about 32. Against the camel bull, the oryx bull, the adult leopard and the lioness, even 32 PCs win only 8–39%. Use them as signs, threats and things to flee."
sub(P('| Eight PCs vs a young jackal'), '| Met head-on | 75% |', '| Met head-on | 78% |')
sub(P('**Ridgeline:**'), 'beat a young jackal 75% of the time', 'beat a young jackal 78% of the time')
sub(P('**Bosses kill.**'), "In the Apex fights it's 0–14%, and in the Boss fights 14–70%", "In the Apex fights it's 0–13%, and in the Boss fights 15–70%")
# ---- tables
def rowsub(key, start, new):
    i = P(key); lines = mb[i].split('\n'); hit = [j for j, l in enumerate(lines) if l.startswith(start)]
    assert len(hit) == 1, (start, hit); lines[hit[0]] = new; mb[i] = '\n'.join(lines)
RT = '| Creature | Tier | Sand |'
for start, new in [
 ('| Desert monitor (young) | Apex |', '| Desert monitor (young) | Apex | 47% | 66% | 70% | 12% | Adaptation | hunts 57% |'),
 ('| Ostrich chick | Apex |', '| Ostrich chick | Apex | 58% | 84% | 64% | 8% | Adaptation | hides 16% |'),
 ('| Sand gazelle (buck) | Apex |', '| Sand gazelle (buck) | Apex | 51% | 88% | 51% | 5% | Adaptation | — |'),
 ('| Striped hyena (yearling) | Apex |', '| Striped hyena (yearling) | Apex | 49% | 79% | 49% | 4% | — | — |'),
 ('| Honey badger (young) | Apex |', '| Honey badger (young) | Apex | 54% | 89% | 54% | 7% | — | — |'),
 ('| Honey badger | Apex |', '| Honey badger | Apex | 52% | 90% | 52% | 8% | — | — |'),
 ('| Jackal (young) | Boss |', '| Jackal (young) | Boss | 48% | 84% | 78% | 2% | Sure-Footed | hunts 66% |'),
 ('| Desert wolf (young) | Boss |', '| Desert wolf (young) | Boss | 50% | 81% | 73% | 4% | Sure-Footed | hunts 66% |'),
 ('| Ostrich (yearling) | Boss |', '| Ostrich (yearling) | Boss | 55% | >99% | 55% | 1% | Adaptation | — |'),
 ('| Striped hyena | Boss |', '| Striped hyena | Boss | 40% | 93% | 40% | 1% | — | — |'),
 ('| Cheetah | Boss |', '| Cheetah | Boss | 58% | 74% | 93% | 7% | — | hunts 90% |'),
 ('| Oryx (yearling) | Boss |', '| Oryx (yearling) | Boss | 53% | 98% | 53% | <1% | Adaptation | — |'),
 ('| Ostrich (big male) | Beyond |', '| Ostrich (big male) | Beyond | \\~32 PCs needed | 8 PCs: 78% | — | 1% | Adaptation | — |'),
 ('| Camel bull (in rut) | Beyond |', '| Camel bull (in rut) | Beyond | 32 PCs: 8% | 8 PCs: 57% | — | 0% | Adaptation | — |'),
 ('| Oryx bull | Beyond |', '| Oryx bull | Beyond | 32 PCs: 39% | 8 PCs: 67% | — | 0% | Adaptation | — |'),
 ('| Caracal | Beyond |', '| Caracal | Beyond | \\~11 PCs needed | 8 PCs: 47% | — | 3% | — | hunts 97% |'),
 ('| Jackal (big male) | Beyond |', '| Jackal (big male) | Beyond | \\~11 PCs needed | 8 PCs: 53% | — | <1% | Sure-Footed | hunts 82% |'),
 ('| Crested porcupine | Beyond |', '| Crested porcupine | Beyond | \\~14 PCs needed | 8 PCs: 24% | — | — | — | — |'),
 ('| Desert leopard (young) | Beyond |', '| Desert leopard (young) | Beyond | \\~20 PCs needed | 8 PCs: 4% | — | <1% | — | hunts 93% |'),
 ('| Desert leopard | Beyond |', '| Desert leopard | Beyond | 32 PCs: 18% | 8 PCs: <1% | — | 0% | — | hunts 100% |'),
 ('| Erg lioness | Beyond |', '| Erg lioness | Beyond | 32 PCs: 26% | 8 PCs: 1% | — | 0% | Sure-Footed | hunts 91% |')]:
    rowsub(RT, start, new)
AT = '| Animal | Hunts or hides |'
for start, new in [
 ('| Ostrich chick |', '| Ostrich chick | hides | 6 | 4 | 16% | 58% | 64% | Apex | 3% |'),
 ('| Desert monitor (young) |', '| Desert monitor (young) | hunts | 10 | 4 | 57% | 47% | 70% | Apex | 0% |'),
 ('| Jackal (young) |', '| Jackal (young) | hunts | 12 | 8 | 66% | 48% | 78% | Boss | 17% |'),
 ('| Desert wolf (young) |', '| Desert wolf (young) | hunts | 12 | 8 | 66% | 50% | 73% | Boss | 16% |'),
 ('| Cheetah |', '| Cheetah | hunts | 15 | 8 | 90% | 58% | 93% | Boss | 15% |'),
 ('| Caracal |', '| Caracal | hunts | 18 | 8 | 97% | 30% | 58% | Beyond (\\~11 PCs) | 13% |'),
 ('| Jackal (big male) |', '| Jackal (big male) | hunts | 14 | 8 | 82% | 26% | 60% | Beyond (\\~11 PCs) | 43% |'),
 ('| Desert leopard (young) |', '| Desert leopard (young) | hunts | 17 | 4 | 99% | <1% | 7% | Beyond (\\~20 PCs) | 60% |'),
 ('| Desert leopard |', '| Desert leopard | hunts | 20 | 8 | 100% | 1% | 4% | Beyond (32 PCs: 18%) | 90% |'),
 ('| Erg lioness |', '| Erg lioness | hunts | 17 | 8 | 98% | 1% | 4% | Beyond (32 PCs: 26%) | 100% |')]:
    rowsub(AT, start, new)
# also the roster table's Firm column header note: Beyond firm figures are 8 PCs now (already labelled per cell)
json.dump({'mb': mb, 'new_at': NEW_AT}, open('mdblocks_new.json', 'w'))
# diff
blocks = json.load(open('blocks117.json'))['blocks']
nb = mb[:NEW_AT] + mb[NEW_AT + 1:]
assert len(nb) == len(orig) == len(blocks)
ch = [k for k in range(len(nb)) if nb[k] != orig[k]]
print('changed', len(ch), 'insert after', blocks[NEW_AT - 1][1])
ops = []
full = lambda i: i if i.startswith('m9') else 'm9tegqpr56c' + i
ops.append({"op": "insert", "target": {"kind": "blocks", "ids": [full(blocks[NEW_AT - 1][1])]}, "side": "after",
            "source": {"as": "markdown", "from": {"kind": "inline", "content": mb[NEW_AT]}}})
for k in ch:
    t, bid, h = blocks[k]
    ops.append({"op": "replace", "target": {"kind": "blocks", "ids": [full(bid)]}, "ifHash": h, "ifRev": 117,
                "with": {"as": "markdown", "from": {"kind": "inline", "content": nb[k]}}})
json.dump({"ops": ops}, open('flank_ops.json', 'w'), ensure_ascii=False)
print(len(json.dumps({"ops": ops}, ensure_ascii=False)))
