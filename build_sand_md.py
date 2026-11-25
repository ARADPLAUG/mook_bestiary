"""Build the sand-calibrated bestiary markdown from the live doc text + sand_final3.json."""
import json, re
SRC = open('bestiary_live_split.md').read().split('\n')
S = json.load(open('sand_final3.json'))
BEY = {}
for f in ('beyond_sand.json', 'beyond_sand2.json'):
    for r in json.load(open(f)): BEY.setdefault(r['name'], {})[r['k']] = r
TIERS = {
 'Weak': ['Gazelle fawn (newborn)', 'Oryx calf (weeks old)', 'Goat kid (weaned, strayed)', 'Lamb (weaned, strayed)', 'Camel calf (newborn)', 'Donkey foal (weeks old)'],
 'Standard': ['Dabb lizard', 'Egyptian dabb', 'Camel calf', 'Feral donkey foal', 'Oryx calf', 'Houbara bustard'],
 'Elite': ['Feral donkey (yearling)', 'Sand gazelle (doe)', 'Nubian ibex (yearling)', 'Feral dog', 'Lappet-faced vulture', "Ram (herder's, fat-tailed)"],
 'Apex': ['Desert monitor (young)', 'Ostrich chick', 'Sand gazelle (buck)', 'Striped hyena (yearling)', 'Honey badger (young)', 'Honey badger'],
 'Boss': ['Jackal (young)', 'Desert wolf (young)', 'Ostrich (yearling)', 'Striped hyena', 'Cheetah', 'Oryx (yearling)'],
 'Beyond': ['Ostrich (big male)', 'Camel bull (in rut)', 'Oryx bull', 'Caracal', 'Jackal (big male)', 'Crested porcupine',
            'Desert leopard (young)', 'Desert leopard', 'Erg lioness']}
OLDNAME = {'Oryx calf (weeks old)': 'Oryx calf (newborn)', 'Goat kid (weaned, strayed)': 'Goat kid (newborn, strayed)',
           'Donkey foal (weeks old)': 'Donkey foal (newborn)'}
HUNTERS = {'Desert monitor (young)', 'Jackal (young)', 'Desert wolf (young)', 'Cheetah', 'Caracal', 'Jackal (big male)',
           'Desert leopard (young)', 'Desert leopard', 'Erg lioness'}
HIDERS = {'Gazelle fawn (newborn)', 'Houbara bustard', 'Dabb lizard', 'Egyptian dabb', 'Ostrich chick'}
KP = {'Weak': 1, 'Standard': 1, 'Elite': 2, 'Apex': 4, 'Boss': 8}
WORD = {2: 'two', 4: 'four', 8: 'eight'}

def pc(x):
    if x is None: return '—'
    if x == 0: return '0%'
    return '<1%' if x < 0.005 else f'{int(x * 100 + 0.5)}%'
def num(x): return f'−{-x}' if x < 0 else str(x)
def sm(x): return f'+{x}' if x > 0 else num(x)
def dmg(d):
    nd, ad, ty = d
    return f'{nd}d' + ('' if ad == 0 else f'+{ad}' if ad > 0 else f'−{-ad}') + f' {ty}'
def rng(xs):
    a, b = min(xs), max(xs); lo = '0' if pc(a) in ('<1%', '0%') else pc(a)[:-1]
    return f'{lo}–{pc(b)}' if pc(a) != pc(b) else pc(a)

# ---- parse the live doc into entries ------------------------------------------------------------
ENT = {}; cur = None
for ln in SRC:
    if ln.startswith('### ') or ln.startswith('## ') or ln.startswith('# '):
        cur = ln[4:] if ln.startswith('### ') else None
        if cur: ENT[cur] = []
        continue
    if cur is not None and not ln.startswith('|'): ENT[cur].append(ln)

# ---- per-entry text edits -----------------------------------------------------------------------
EDITS = {
 'Oryx calf (weeks old)': [
  ('wobbles out of the shade of a thorn tree', 'trots out of the shade of a thorn tree'),
  ('A days-old Arabian oryx calf, tan rather than white, with two knobs where its horns will grow. It totters after its mother',
   'An Arabian oryx calf a few weeks old, tan rather than white, with two knobs where its horns will grow. It trots after its mother'),
  ("It can't really hurt you, but it keeps coming.",
   "It can't really hurt you, but it keeps coming. It hasn't yet found its feet on loose sand, and flounders there as badly as the PC.")],
 'Goat kid (weaned, strayed)': [
  ("A black, floppy-eared kid that has strayed from a herder's flock.", "A weaned black kid a few months old, floppy-eared, strayed from a herder's flock."),
  ('Small and clumsy, but it stands its ground longer than the wild newborns.', 'Small and clumsy, worse on loose sand, but it stands its ground longer than the wild young.')],
 'Donkey foal (weeks old)': [('A fuzzy grey-brown foal with enormous ears,', 'A fuzzy grey-brown foal a few weeks old, with enormous ears,')],
 'Camel calf (newborn)': [('Big enough to be easy to hit, but heavy to hold down.',
   "Big enough to be easy to hit, but heavy to hold down, and its broad, padded feet already carry it over loose sand better than the PC's.")],
 'Egyptian dabb': [('It hits harder with its tail too.', 'It hits harder with its tail too. It keeps to gravel, and on loose sand it is as clumsy as the PC.')],
 'Ostrich (yearling)': [("It's big enough to resist a pin, but four PCs piling on usually get there. Rocks don't help (43% against 53% bare-handed).",
   "It's big enough to resist a pin, and on sand it takes eight PCs piling on to get there. Rocks barely help (53% against 51% bare-handed).")],
 'Honey badger (young)': [('(see Honey badger, Apex)', '(see Honey badger, below)')],
 'Caracal': [('It hunts by ambush, which makes it a Boss.', 'It hunts by ambush, which on sand puts it beyond Boss.')],
 'Ostrich (big male)': [('Eight PCs win 54%, mostly by piling on until they can pin him. With rocks: 61%.',
   "On firm ground eight PCs win 54%, mostly by piling on until they can pin him (61% with rocks). On loose sand, which he runs over and the PCs flounder in, no crowd gets there.")],
 'Desert leopard (young)': [('It goes for the throat: in a four-PC fight a PC dies 63% of the time. Even head-on, four PCs win only 30%, and it hunts by ambush, which takes about thirteen PCs to break even.',
   'It goes for the throat: in a four-PC fight a PC dies 61% of the time. Even head-on, four PCs win only 6% on sand, and it hunts by ambush, which takes about 23 PCs to break even there.')],
}
EXTRA = {
 'Dabb lizard': ' The Egyptian dabb is bigger and slower.',
 'Camel calf': ' The PC wins by pinning it or hurting it until it runs.',
 'Honey badger': ' Flexibility is included: it slips holds often, and only a crowd keeps it pinned.',
 'Jackal (young)': ' Its size barely matters: the ambush is the danger.',
 'Cheetah': ' A lean female. A point more of Striking ST and HP (bite 1d−2) and the PCs win only 38%.',
 'Striped hyena': ' The odds sit at a cliff: a point less of Lifting ST and the PCs win 83%.',
 'Oryx (yearling)': " The horns' reach isn't modelled; at the table it should strike first.",
}

def bey(n, k, f='p'): return BEY.get(n, {}).get(k, {}).get(f)
BEYOND_RES = {
 'Ostrich (big male)': f"On sand even 32 PCs win only {pc(bey('Ostrich (big male)', 32))} (eight PCs: {pc(bey('Ostrich (big male)', 8))}), and a PC dies in nearly every fight. On firm ground eight PCs win 54% (61% with rocks), and a PC dies 89% of the time.",
 'Camel bull (in rut)': f"On sand even 32 PCs win only {pc(bey('Camel bull (in rut)', 32))} (eight PCs: {pc(bey('Camel bull (in rut)', 8))}). On firm ground eight PCs win 52%, and a PC dies 75% of the time.",
 'Oryx bull': f"On sand even 32 PCs win only {pc(bey('Oryx bull', 32))} (eight PCs: {pc(bey('Oryx bull', 8))}). On firm ground eight PCs win 51%, and a PC dies 78% of the time. The horns' reach isn't modelled; at the table it should strike first.",
 'Caracal': f"On sand it takes about 11 PCs to break even across its ambushes: eight win {pc(bey('Caracal', 8))} (surprise {pc(bey('Caracal', 8, 'surprise'))}; head-on, {pc(bey('Caracal', 8, 'head'))}) and twelve {pc(bey('Caracal', 12))}. On firm ground eight PCs win 49%.",
 'Jackal (big male)': f"On sand it takes about 11 PCs to break even across its ambushes: eight win {pc(bey('Jackal (big male)', 8))} (surprise {pc(bey('Jackal (big male)', 8, 'surprise'))}; head-on, {pc(bey('Jackal (big male)', 8, 'head'))}) and twelve {pc(bey('Jackal (big male)', 12))}; a PC dies in {pc(bey('Jackal (big male)', 8, 'death'))} of the eight-PC fights. On firm ground eight PCs win 51%.",
 'Crested porcupine': f"On sand eight PCs win {pc(bey('Crested porcupine', 8))} and sixteen {pc(bey('Crested porcupine', 16))}; a PC dies in {pc(bey('Crested porcupine', 8, 'death'))} of these fights. On firm ground eight PCs win 26%.",
 'Desert leopard (young)': f"On sand it takes about 23 PCs to break even across its ambushes (four PCs: {pc(bey('Desert leopard (young)', 4))}, surprise {pc(bey('Desert leopard (young)', 4, 'surprise'))}; sixteen: {pc(bey('Desert leopard (young)', 16))}; 24: {pc(bey('Desert leopard (young)', 24))}). On firm ground, about 13.",
 'Desert leopard': f"On sand even 32 PCs win only {pc(bey('Desert leopard', 32))} across its ambushes (surprise {pc(bey('Desert leopard', 32, 'surprise'))}); head-on, eight PCs win {pc(bey('Desert leopard', 8, 'head'))}. On firm ground it takes about 21 PCs.",
 'Erg lioness': f"On sand even 32 PCs win only {pc(bey('Erg lioness', 32))} across her ambushes (surprise {pc(bey('Erg lioness', 32, 'surprise'))}); head-on, eight PCs win {pc(bey('Erg lioness', 8, 'head'))}. On firm ground it takes about 18 PCs.",
}

def result(n, beh):
    o = S[n]; t = o['tier']
    if t == 'Beyond':
        s = BEYOND_RES[n]
    else:
        k = KP[t]; p, firm, solo, sur, head = pc(o['p']), pc(o['firm']), pc(o.get('solo')), pc(o.get('surprise')), pc(o.get('head'))
        if t == 'Weak':
            if n in HIDERS: s = f'It hides: counting how often a pair gets surprise ({sur}), a lone PC beats them {p} of the time on sand; head-on, {head}. On firm ground, {firm}.'
            else: s = f'A lone PC beats a pair {p} of the time on sand ({firm} on firm ground); one alone, {solo}.'
        elif t == 'Standard':
            if n in HIDERS: s = f'It hides: counting how often it gets surprise ({sur}), the PC wins {p} on sand; head-on, {head}. On firm ground, {firm}.'
            else: s = f'On sand the PC wins {p} ({firm} on firm ground).'
        else:
            w = WORD[k]
            if n in HUNTERS: s = f"Ambush tier: on sand {w} PCs win {p} across its ambushes (surprise {sur}); head-on they'd win {head}. On firm ground, {firm}."
            elif n in HIDERS: s = f'It flattens itself to hide: counting how often it gets surprise ({sur}), {w} PCs win {p} on sand; head-on, {head}. On firm ground, {firm}.'
            else: s = f'On sand {w} PCs win {p} ({firm} on firm ground); one PC alone wins {solo}.'
            if o['death'] >= 0.05: s += f' In the {w}-PC fight a PC dies {pc(o["death"])} of the time.'
            if n in HUNTERS and o['death'] >= 0.05: pass
    s += EXTRA.get(n, '')
    return '- ' + (beh + ' ' if beh else '') + s

ATK = re.compile(r'^- \*\*(.+?)\*\* (\d+): (.+?) · \*\*DR\*\* (\d+)(.*)$')
def stat_lines(n):
    o = S[n]
    return [f"- **Lifting ST** {o['LST']} · **Striking ST** {o['SST']} · **CO** {o['CO']} · **PR** {o['PR']} · **IN** {o['IN']} · **AR** {o['AR']} · **CH** {o['CH']} · **Athleticism** {o['ATH']} · **Fortitude** {o['FORT']}",
            f"- **HP** {o['HP']} · **FP** {o['FP']} · **Speed** {o['speed']:.2f} · **Move** {o['move']} · **Dodge** {o['dodge']} · **Vision** {o['vis']} · **SM** {sm(o['SM'])}"]
def traits_prefix(n):
    a = S[n]['adapted']
    return 'Terrain Adaptation (Sand), ' if a == 'TA' else 'Sure-Footed (Sand), ' if a == 'SF' else ''

def build_entry(n):
    src = ENT[OLDNAME.get(n, n)]
    text = '\n'.join(src)
    for a, b in EDITS.get(n, []):
        assert a in text, (n, a); text = text.replace(a, b)
    lines = text.split('\n'); out = []; i = 0; had_result = False; traits_at = None
    while i < len(lines):
        ln = lines[i]
        if ln.startswith('- **Lifting ST**'): out += stat_lines(n)
        elif ln.startswith('- **HP**'): pass
        elif ATK.match(ln):
            m = ATK.match(ln); o = S[n]
            assert int(m.group(4)) == o['DR'], (n, ln)
            out.append(f"- **{m.group(1)}** {o['skill']}: {dmg(o['dmg'])} · **DR** {o['DR']}{m.group(5)}")
        elif ln.startswith('- **Traits:**'):
            out.append('- **Traits:** ' + traits_prefix(n) + ln[len('- **Traits:** '):]); traits_at = len(out)
        elif ln.startswith('- **Other') or ln.startswith('- **Skills'):
            if out and out[-1].startswith('- '): out.append('')
            out.append('* ' + ln[2:])
        elif ln.startswith('- ') and traits_at is not None and not had_result and not ln.startswith('- **Spines'):
            m = re.match(r'^- (\*\*Behaviour \(IN \d\):\*\* .*?\.)(?: |$)', ln)
            out.append(result(n, m.group(1) if m else None)); had_result = True
        else: out.append(ln)
        i += 1
    if not had_result:
        out.insert(traits_at, result(n, None))
    while out and out[-1] == '': out.pop()
    return [f'### {n}'] + out

NEW = {}
NEW['Lamb (weaned, strayed)'] = """> A woolly brown-and-white lamb with a heavy, swinging rump stands alone in the middle of the bowl, bleating. It watches you come and stamps a forefoot. When you get close it drops its head and rams your knees.

A weaned lamb of the herders' fat-tailed sheep, a few months old, its tail already a broad pad of fat. It has strayed from the flock and is frightened and stubborn at once: it won't go far from where it lost the others, and it butts anyone who crowds it. It is heavier than the goat kid and harder to hold down, but slow, and it flounders in loose sand.

*On the trail:* sheep droppings and split-hoof tracks mixed with the goats', near a herders' track between the bowls. A lost lamb means a herder out looking for it.

@STATS
- **Butt** @SK: @DMG · **DR** 0
- **Traits:** Cowardice (9)
@RESULT

* **Other senses:** Hearing 12 · Taste/Smell 12
* **Other traits:** Peripheral Vision; Striker (head, crushing); Temperature Tolerance 1 (heat); Noisy 1 (bleats); used to people, so it approaches rather than hides.
* **Skills:** none; Stealth at default 1 (CO−5)."""
NEW['Nubian ibex (yearling)'] = """> On a ledge of the outcrop stands a stocky, sandy-brown goat with a pale belly and short, thick horns sweeping back over its neck. It leaps down onto the sand, lands badly, and turns to face you with its head lowered.

A year-old Nubian ibex, strayed down from the rocky outcrops into the dunes. On rock it is the surest-footed animal on the trail; on loose sand it flounders as the PCs do. Its horns are still short, but it rears and clashes down with them the way ibex fight each other, and it is quick and agile.

*On the trail:* the rocky outcrops and ridges that rise between the bowls, and seeps at the foot of the rock at dawn. The herd keeps to the rock; a lone yearling on the sand has been pushed out.

@STATS
- **Butt** @SK: @DMG · **DR** 0
- **Traits:** Cowardice (9)
@RESULT

* **Other senses:** Hearing 13 · Taste/Smell 13
* **Other traits:** Peripheral Vision; Striker (horns, crushing); Sure-Footed (Rock)†: on rock it ignores the bad footing, which the calibration doesn't cover; Temperature Tolerance 1 (heat).
* **Skills:** Stealth 11 (CO−1); Climbing 14 (CO+2); Jumping 13 (CO+1)."""
NEW['Feral dog'] = """> A lean, sandy-yellow dog with a curled tail and torn ears trots out from behind a dune, head low. It doesn't bark. It circles you once, just out of reach, and its lip lifts off its teeth.

A pariah dog gone wild: lean, prick-eared and curl-tailed, from the camps along the trail, living now by scavenging and stealing. It knows people, so it neither runs from them nor trusts them. It circles, darts in for the legs and gets out again. It is quick, but half-starved and lightly built, and its bite is shallow.

*On the trail:* abandoned camps and herders' refuse, often in twos and threes. Tracks like a jackal's but rounder, and a camp's leavings dragged off and torn open.

@STATS
- **Bite** @SK: @DMG · **DR** 0
- **Traits:** Cowardice (9)
@RESULT

* **Other senses:** Hearing 14 · Taste/Smell 15
* **Other traits:** Discriminatory Smell; Sharp Teeth; Temperature Tolerance 1; knows people, so shouting and feints don't scare it.
* **Skills:** Stealth 10 (CO+0); Tracking 14 (Taste/Smell−1)."""
NEW['Lappet-faced vulture'] = """> A huge dark bird with a bare, wrinkled pink head and folds of skin hanging from its face stands over the carcass, wings half open. It's as tall as a child. It hisses, hops toward you and stabs with a hooked beak as big as your fist.

The biggest vulture over the erg: bare pink-and-red head, lappets of skin hanging at its cheeks, and a massive hooked beak that tears hide the other vultures can't. Gorged at a carcass it's slow to take off, so it fights for its place, hopping and stabbing. Once it gets into the air it's gone.

*On the trail:* a ring of vultures on the sand, or circling overhead, marks a kill or a death. The lappet-faced arrives last and takes the carcass from the others.

@STATS
- **Beak** @SK: @DMG · **DR** 0
- **Traits:** Cowardice (9)
@RESULT

* **Other senses:** Hearing 10 · Taste/Smell 9
* **Other traits:** Flight (Winged; Air Move 16)†; Cast-Iron Stomach; Striker (beak, cutting); hops on the ground (Move 4). † A panicked vulture flies off, so there's no chasing it.
* **Skills:** none; Stealth at default 4 (CO−5)."""
NEW["Ram (herder's, fat-tailed)"] = """> A big ram with a heavy fleece and a broad, wobbling fat tail stands across the path. Thick horns curl down past its eyes. It backs up three steps, lowers its head, and charges.

A breeding ram of the herders' fat-tailed sheep, heavy and stubborn, with curled horns and a fleece thick enough to blunt a punch. It isn't quick or clever, and the PCs will see the charge coming, but it is heavy to hold and hits like a thrown sack of stones.

*On the trail:* with the flock and its herder, or alone near a herders' track. A ram is somebody's property, and the herders will want to know what happened to it.

@STATS
- **Butt** @SK: @DMG · **DR** 1 (fleece)
- **Traits:** Cowardice (9)
@RESULT

* **Other senses:** Hearing 12 · Taste/Smell 12
* **Other traits:** Peripheral Vision; Striker (horns, crushing); Temperature Tolerance 1 (heat); Stubbornness.
* **Skills:** none; Stealth at default 1 (CO−5)."""
BEH3 = '**Behaviour (IN 3):** reflex attacks, Committed Attacks, All-Out Defense below 1/3 HP.'
NEWBEH = {'Nubian ibex (yearling)': BEH3, "Ram (herder's, fat-tailed)": BEH3,
          'Feral dog': '**Behaviour (IN 4):** quickest kill (Deceptive Attacks, extra effort, legs and neck); several dogs focus one target.'}
def build_new(n):
    o = S[n]; t = NEW[n]
    t = t.replace('@STATS', '\n'.join(stat_lines(n))).replace('@SK', str(o['skill'])).replace('@DMG', dmg(o['dmg']))
    t = t.replace('@RESULT', result(n, NEWBEH.get(n)))
    return [f'### {n}'] + [''] + t.split('\n')

def entry(n):
    if n in NEW: return build_new(n)
    e = build_entry(n)
    return e

# ---- numbers for the prose --------------------------------------------------------------------
T = {t: [S[n] for n in ns] for t, ns in TIERS.items()}
def fld(t, f, names=None): return [o[f] for o in T[t] if (names is None or o['name'] in names) and o.get(f) is not None]
maxstall = max((o.get('stall') or 0, o['name']) for o in S.values() if o['tier'] != 'Beyond')
heads = lambda t: [o['head'] for o in T[t] if o.get('head') is not None]
deaths = lambda t: fld(t, 'death')

md = []
A = md.append
A('# Erg Trail Bestiary'); A('')
A(SRC[2]); A('')
A('## How the tiers are set'); A('')
A('Each tier is twice the last, with Standard equal to one reference PC. A creature belongs to a tier when this matchup is a coin flip on loose sand:'); A('')
A('| Tier | Matchup at 50% |'); A('| --- | --- |')
for t, m in (('Weak', '1 PC vs 2 of them'), ('Standard', '1 PC vs 1'), ('Elite', '2 PCs vs 1'), ('Apex', '4 PCs vs 1'), ('Boss', '8 PCs vs 1')): A(f'| {t} | {m} |')
A('')
A('**Reference PC:** 6 in every stat (Lifting and Striking ST, CO, PR, IN, AR, CH, Athleticism, Fortitude, HP, FP, Will, Vision and the other senses, Move). Basic Speed 3.00, Dodge 6. Brawling-6 (1 point): punch 1d−5 cr, kick 1d−4 cr at 4, Stamp Kick 1d−3 cr at 3 against a lying foe, Parry 6. Grapples at CO 6. Bare-handed, at full health, on loose sand, no surprise. He has no sand traits. With FP 6 he gets four Feverish Defenses a fight (see below).'); A('')
A("**Footing.** The tiers are set on loose sand, the Erg Trail's usual ground, which is bad footing: anyone not adapted to it takes −2 on every attack roll (strikes and grabs alike) and −1 on every active defence. The reference PC isn't adapted. Animals with **Terrain Adaptation (Sand)** \\[5\\] (the camels, the grown sand gazelles, the oryx past their first weeks, the ostriches, the houbara, the dabb lizard and the desert monitor) or **Sure-Footed (Sand)** \\[1\\] (the jackals, the young desert wolf and the lioness) ignore both. Everything else flounders as the PC does. Each stat block also gives the same matchup on firm ground (gravel pans, rock, packed bowl floors). Nearly everything is easier for the PCs there, the adapted animals most of all; the exception is the unadapted Weak young, which are far harder."); A('')
wk = T['Weak']
A('**What passes the Weak test.** Because a PC can restrain only one animal at a time, a Weak animal has to be something he can survive while its partner keeps at him. Only one profile does that: clumsy for its size (CO 5–7, the smaller the clumsier), unarmoured, frail (HP 2–7), with a weak crushing attack that injures him only on a high roll, and Cowardice, so that one injuring punch sends it running. On the Erg Trail that means the young of the herds: the newborns of the adapted ones (fawn, camel calf), and the unadapted young at a few weeks or months, when the sand slows them as much as it slows the PC. Anything with armour or a cutting bite, even a lizard he beats 9 times in 10, wins as a pair.'); A('')
A(f"Calibrated by simulation, 1,500 fights per creature on loose sand, under the campaign's rules: Martial Arts maneuvers, hit locations, Accumulated Wounds, Realistic Injury, Limiting Dodges, grappling (B370–371, MA121), the Cowardice morale rule (check on the first hit that injures, and again below 1/3 HP), and **Feverish Defense** (B357) on every active defence. Everyone, PC or animal, spends 1 FP for +2 on each defence roll, as long as that leaves them at or above 1/3 of their FP. The reference PC gets four of these a fight, an adult animal six to nine, and a newborn two. When a PC weighs a grab, he counts the allies free to pile on; and for each animal the PCs fight whichever way serves them better, expecting the animal's +2 or not. The firm-ground figures are the same animals at the same sizes, 800 fights each. Fights still going after 200 rounds count as stalemates; the most is {pc(maxstall[0])}, for the newborn camel calf."); A('')

A('## Roster at a glance'); A('')
A("*Sand* is the PC side's win odds in the tier matchup on loose sand, as the animal really fights; *Firm* is the same matchup on firm ground. For an animal that hunts by ambush or instinctively hides, both count how often it gets surprise on the PCs (its Stealth lying still against their best Vision) and the fight either way. *Head-on* is the sand matchup with no surprise; for animals that neither hunt nor hide, it's the same as Sand. *Solo* is one PC against one, head-on, on sand. See Ambush danger, below."); A('')
A('| Creature | Tier | Sand | Firm | Head-on | Solo | Sand trait | Surprise |'); A('| --- | --- | --- | --- | --- | --- | --- | --- |')
TR = {'TA': 'Adaptation', 'SF': 'Sure-Footed', '': '—'}
for t, ns in TIERS.items():
    if t == 'Beyond': continue
    for n in ns:
        o = S[n]; sur = ('hides ' if n in HIDERS else 'hunts ' if n in HUNTERS else '') + (pc(o['surprise']) if (n in HIDERS or n in HUNTERS) else '—')
        A(f"| {n} | {t} | {pc(o['p'])} | {pc(o['firm'])} | {pc(o.get('head') if o.get('head') is not None else o['p'])} | {pc(o['solo'] if t != 'Standard' else (o.get('head') if o.get('head') is not None else o['p']))} | {TR[o['adapted']]} | {sur} |")
BROWS = [('Ostrich (big male)', f"32 PCs: {pc(bey('Ostrich (big male)', 32))}", '8 PCs: 54%', '—'),
         ('Camel bull (in rut)', f"32 PCs: {pc(bey('Camel bull (in rut)', 32))}", '8 PCs: 52%', '—'),
         ('Oryx bull', f"32 PCs: {pc(bey('Oryx bull', 32))}", '8 PCs: 51%', '—'),
         ('Caracal', '\\~11 PCs needed', '8 PCs: 49%', f"hunts {pc(bey('Caracal', 8, 'surprise'))}"),
         ('Jackal (big male)', '\\~11 PCs needed', '8 PCs: 51%', f"hunts {pc(bey('Jackal (big male)', 8, 'surprise'))}"),
         ('Crested porcupine', '\\~13 PCs needed', '8 PCs: 26%', '—'),
         ('Desert leopard (young)', '\\~23 PCs needed', '\\~13 PCs needed', f"hunts {pc(bey('Desert leopard (young)', 24, 'surprise'))}"),
         ('Desert leopard', f"32 PCs: {pc(bey('Desert leopard', 32))}", '\\~21 PCs needed', f"hunts {pc(bey('Desert leopard', 32, 'surprise'))}"),
         ('Erg lioness', f"32 PCs: {pc(bey('Erg lioness', 32))}", '\\~18 PCs needed', f"hunts {pc(bey('Erg lioness', 32, 'surprise'))}")]
for n, s, f, sur in BROWS:
    A(f"| {n} | Beyond | {s} | {f} | — | {pc(bey(n, 1, 'solo'))} | {TR[S[n]['adapted']]} | {sur} |")
A('')
outside = sorted([(o['p'], o['name']) for t in TIERS if t != 'Beyond' for o in T[t] if not 0.45 <= o['p'] <= 0.555])
A(f"**Grappling is how the PCs win.** Against Standard and up, the PCs nearly always win by grabbing the animal, taking it down and pinning it; punches and kicks rarely injure, and on sand they land less often still. Weak animals are the exception: the PC wins by pinning one and spooking the other with an injuring blow. Even the big animals that resist pins (the yearling ostrich, the camel calf) mostly end up pinned, because every extra grappler adds +4. Rocks barely matter: against the yearling ostrich they lift eight PCs from 51% to 53%, since the rock hand can't grapple. Entries outside 45–55% are as close as the steps allow: one point of ST or HP moves the odds past 50. The adult striped hyena ({pc(S['Striped hyena']['p'])}) and the cheetah ({pc(S['Cheetah']['p'])}) sit on either side of such a cliff."); A('')

A('## Stat block notes'); A('')
A('All creatures have Will 10 and no Parry. FP equals Athleticism for adults and yearlings, but the young tire fast: newborns have FP 4 and young of a few weeks or months FP 8, whatever their Athleticism. In a fight FP buys Feverish Defense, so a creature with more of it is harder to land a blow or a grab on. SM applies to attacks and grabs against them (an SM −3 animal is grabbed at CO 6−3). In pin contests (only) the larger side gets +3 per point of SM difference. Behaviour follows the campaign\'s IN tactics: IN 1–3 act on reflex, IN 4 picks the quickest kill, and CH 4+ focus fire. A grappled animal bites its grappler at −4 or tries to break free; one that panics while held tries to break free, then runs.'); A('')
A('**Split ST and HT** (this bestiary only). ST and HT are each split in two, at 5 points a level for each half. *Lifting ST* covers Basic Lift and every grappling contest: grab-and-hold, takedown, pin, holding on and breaking free. *Striking ST* sets thrust and swing damage. *Athleticism* covers effort: FP, fatigue, running, swimming and climbing. *Fortitude* covers toughness: HP, knockdown and stun, death and consciousness checks, bleeding, disease, poison and recovery. Each animal\'s split follows its build (a camel bull is far harder to shift than its bite is strong; an ostrich kicks far harder than it can hold on; reptiles tire fast but are hard to hurt), and the whole roster was re-sized to its tiers on sand afterwards. An older stage of a species never has less ST or HP than a younger one. Where a variant is quoted at a single ST ("ST 21"), both halves take that value.'); A('')
A("**Sand traits.** Terrain Adaptation (Sand) and Sure-Footed (Sand) lead each adapted animal's Traits line, because they change its fight; see Footing, above. In the simulation both cancel the whole bad-footing penalty. Unadapted animals and the PCs take it in full."); A('')
# keep the read-aloud note and senses block from the live doc
i0 = SRC.index('The quoted box at the top of each entry is read-aloud text for the player. It describes only what the PC can see, hear and smell, with no names or numbers. Everything below it is GM-only.')
j0 = SRC.index('## Weak')
for ln in SRC[i0:j0]:
    A(ln.replace('which assumed open ground, daylight and no surprise', 'which assumed open sand, daylight and no surprise'))

INTRO = {
 'Weak': f"One PC beats a pair half the time on sand; alone, any one of these is nearly harmless ({rng(fld('Weak', 'solo'))}). The bowls are where the herds drop their young, so these turn up wherever the trail meets a herd. A mother is never far off; that's the GM's call, not the calibration. The PC wins by pinning one and spooking the other with a blow that draws blood. Off the sand the tier breaks apart: on firm ground the weeks-old and weaned young of the unadapted herds win as a pair four times in five (the PC wins {rng(fld('Weak', 'firm', ['Oryx calf (weeks old)', 'Goat kid (weaned, strayed)', 'Lamb (weaned, strayed)', 'Donkey foal (weeks old)']))}), while the adapted newborn camel calf becomes a walkover ({pc(S['Camel calf (newborn)']['firm'])}).",
 'Standard': f"An even fight for one PC on sand. Everything here is slow, clumsy or small, and the dabbs and the bustard hide. Four of the six are adapted to sand, so on firm ground they're easier ({rng(fld('Standard', 'firm', ['Dabb lizard', 'Camel calf', 'Oryx calf', 'Houbara bustard']))}); the Egyptian dabb and the feral donkey foal aren't, and stay close to even there.",
 'Elite': f"Two PCs beat one half the time on sand; one PC alone wins {rng(fld('Elite', 'solo'))}. None of these hunts by ambush. Two PCs win by one grabbing while the other helps take it down and pin it. Only the doe is adapted to sand. On firm ground every one of them is easier ({rng(fld('Elite', 'firm'))}).",
 'Apex': f"Four PCs beat one half the time on sand; one PC alone wins {rng(fld('Apex', 'solo'))}. The buck, the young hyena and the badgers are measured head-on. The young monitor hunts by ambush and the ostrich chick hides, so they're measured across their surprise attempts: met head-on, four PCs would beat them {rng(heads('Apex'))} of the time.",
 'Boss': f"Eight PCs beat one half the time on sand. The yearling ostrich, the striped hyena and the yearling oryx are measured head-on; the young jackal, the young wolf and the cheetah across their ambushes (head-on, eight PCs win {rng(heads('Boss'))}). These kill: at least one PC dies in {rng(deaths('Boss'))} of the eight-PC fights.",
 'Beyond': f"These beat any reasonable group of reference PCs on sand. Five of them (the big male ostrich, the camel bull, the oryx bull, the caracal and the big male jackal) were Bosses on firm ground, where eight PCs win 49–54% against them; loose sand hobbles the PCs, and all of those but the caracal are adapted to it. The caracal and the big male jackal break even at about 11 PCs, the porcupine at about 13, and the young leopard at about 23. Against the big male ostrich, the camel bull, the oryx bull, the adult leopard and the lioness, even 32 PCs win only {rng([bey(n, 32) for n in ('Ostrich (big male)', 'Camel bull (in rut)', 'Oryx bull', 'Desert leopard', 'Erg lioness')])}. Use them as signs, threats and things to flee.",
}
for t in TIERS:
    A(f'## {t if t != "Beyond" else "Beyond Boss"}'); A(''); A(INTRO[t]); A('')
    for n in TIERS[t]:
        md.extend(entry(n)); A('')
# firm-ground lion table
A('| Animal (firm ground) | PC side\'s odds (ambush counted for the cats) |'); A('| --- | --- |')
A('| Erg lion, male (ST 21) | 8 PCs: 1% · 16 PCs: 16% |'); A('| Erg lion, big male (ST 26) | 16 PCs: 1% |'); A('| Big leopard (ST 18) | 8 PCs: 0% · 16 PCs: 4% |'); A('')

A('## Between tiers'); A('')
fox = json.load(open('sand_tune2.json')); fox = [o for o in fox if o['name'] == "Rüppell's fox"][0]
A("These don't fit any tier at a believable size, but they're still on the trail. The first three are firm-ground figures, from before the sand calibration:"); A('')
A('- **Young dabb lizard (ST 2):** too slippery for Weak. Feverish Defense makes it so hard to catch that the fights drag on, and a lone PC beats a pair only 7% of the time (one alone, 27%). Treat it as a nuisance to walk past.')
A('- **Caracal kitten (ST 2):** between Elite and Apex; two PCs win 36% head-on.')
A('- **Male lion:** even the lioness is beyond Boss, and a grown male (ST 21+) more so (see the table above).')
A(f"- **Rüppell's fox:** a small, big-eared sand fox, adapted to sand and nearly impossible to catch on it. At any believable size two PCs win only 10–24% on sand, because it dodges far more than it hurts; it is a thief at the camp, not a fight. (On firm ground, {pc(fox['firm'])}.)")
A('- **Desert monitor (young) as a Boss:** it can\'t be sized to eight PCs. One point of ST flips the odds from 66% to 23%, so it stays Apex.')
A('')

A('## Running the Erg Trail'); A('')
A("**Grab, take down, pin.** The PCs' real weapon is their hands. A pin counts as a win: the animal is restrained, and what happens to it next is the GM's call. A pinned animal still rolls to break free every turn (the pinner gets +10), and it goes free if the pinner is taken out. Each PC holds only one animal, so **never let the PCs be outnumbered**: two animals the PC would beat one at a time are a lost fight, unless they're Weak."); A('')
A("**Mind the ground.** Every number here is for loose sand. On gravel, rock or a packed bowl floor, check the Firm column. Most fights are easier there, the adapted animals' most of all (a yearling oryx that takes eight PCs on sand is a near-certain win for them on gravel), but the weeks-old and weaned young of the unadapted herds are far harder: a pair of them beats a lone PC four times in five. The sand is the PCs' enemy as much as anything that lives on it."); A('')
A("**Morale needs blood.** Cowardice checks only on an injuring hit, and a 1d−5 punch injures on a 6 at best (never through DR 1). So animals rarely run, except the young dabb and ostriches."); A('')
jy = S['Jackal (young)']
A('**The ridgeline ambush.** A young jackal (Stealth 12) against Vision 6, with eight PCs facing one young jackal on sand:'); A('')
A('| Eight PCs vs a young jackal | PCs win |'); A('| --- | --- |')
A(f"| Met head-on | {pc(jy['head'])} |"); A(f"| It ambushes (surprise {pc(jy['surprise'])} of the time) | {pc(jy['p'])} |"); A('')
A('With no Combat Reflexes, any surprise is total.'); A('')
A('### Ambush danger'); A('')
A('For the animals that hunt by ambush, the real danger is the blend of two numbers: how often its ambush gets surprise, and how the fight goes either way. An ambush that fails is an ordinary fight; one that succeeds is a much worse one. Stealth here is the animal lying in wait: its Stealth plus Silence (taken as +2 per level while motionless) for the cats, or plus Chameleon (+2 while motionless) for the hiders, against the best Vision 6 among the PCs. All figures are on sand.'); A('')
A('| Animal | Hunts or hides | Stealth lying still | PCs | Gets surprise | PCs win (surprise counted) | Head-on | Tier | A PC dies |')
A('| --- | --- | --- | --- | --- | --- | --- | --- | --- |')
for n in ['Gazelle fawn (newborn)', 'Dabb lizard', 'Egyptian dabb', 'Houbara bustard', 'Ostrich chick', 'Desert monitor (young)', 'Jackal (young)', 'Desert wolf (young)', 'Cheetah']:
    o = S[n]; t = o['tier']; k = '1 vs 2' if t == 'Weak' else str(KP[t])
    A(f"| {n} | {'hides' if n in HIDERS else 'hunts'} | {o['stealth']} | {k} | {pc(o['surprise'])} | {pc(o['p'])} | {pc(o['head'])} | {t} | {pc(o['death'])} |")
for n, k, tier in [('Caracal', 8, 'Beyond (\\~11 PCs)'), ('Jackal (big male)', 8, 'Beyond (\\~11 PCs)'), ('Desert leopard (young)', 4, 'Beyond (\\~23 PCs)'),
                   ('Desert leopard', 8, 'Beyond (32 PCs: ' + pc(bey('Desert leopard', 32)) + ')'), ('Erg lioness', 8, 'Beyond (32 PCs: ' + pc(bey('Erg lioness', 32)) + ')')]:
    A(f"| {n} | hunts | {S[n]['stealth']} | {k} | {pc(bey(n, k, 'surprise'))} | {pc(bey(n, k))} | {pc(bey(n, k, 'head'))} | {tier} | {pc(bey(n, k, 'death'))} |")
A('')
A('These hunters are tiered by these numbers. More PCs means more pairs of eyes, so a bigger group is surprised less often, which is part of why doubling the PCs helps so much. Size matters far less than Stealth: a jackal pup is nearly as dangerous from ambush as a grown one. Hiders count too: an animal whose instinct is to freeze and blend in (the fawn, the bustard, the dabbs, the ostrich chick) gets the same surprise roll, and a PC who blunders onto one is surprised by whatever it does next. Animals that run or stand their ground (the grazers once grown, the camels, donkeys, sheep, goats, dogs, vulture, hyenas, badgers and porcupine) don\'t hide by instinct, so their encounters start head-on.'); A('')
A(f"**Bosses kill.** Against Elite animals a PC dies in {rng(deaths('Elite'))} of fights. In the Apex fights it's {rng(deaths('Apex'))}, and in the Boss fights {rng(deaths('Boss'))} (the yearling ostrich is the killer)."); A('')
A("**Model notes.** Several grapplers on one animal are treated like one creature with extra arms: +4 per extra PC to takedown, pin and holding on. Per the GM's ruling, the SM bonus (+3 per point to the larger side) applies only to pins; SM still modifies the roll to grab, as it does any attack. Bad footing is a flat −2 to attack and −1 to defend for the unadapted; it doesn't change Move, posture or the odds of falling. Strangling, Kiss the Wall and Harsh Realism for Unarmed aren't modelled: strangling is rarely viable at Lifting ST 6, there are no walls on open sand, and no animal here has DR 3+. Every number assumes full HP and FP; a party that has already spent FP on Feverish Defense in an earlier fight is weaker than its tier says."); A('')
A('### A tutorial run'); A('')
A('1. **Enter low (bowl floor):** the young of the herds, the Weak tier: a pair is a fair fight for one PC and teaches that a blow that draws blood makes things run. Then the dabb lizards at their burrows teach grab-and-pin, with a grown or Egyptian dabb, a camel calf or a houbara on foot as the first real one-on-one coin flip.')
A('2. **Climb (the slopes):** a sand gazelle doe standing over her fawn, a strayed ibex or ram, a feral dog at an abandoned camp, a vulture at a carcass: Elite, a fight for two, not one. A porcupine on the path teaches that some things you walk around.')
A('3. **Ridgeline:** the young monitor and the ostrich chick are Apex because they surprise; young jackals and wolves are Bosses for the same reason, and the big male jackal and the caracal beyond Boss. Keep watch and stay off the skyline: eight PCs who would beat a young jackal ' + pc(jy['head']) + ' of the time head-on win only ' + pc(jy['p']) + ' if it ambushes them.')
A('4. **Descend into the next bowl:** a leopard\'s kill, lion tracks, a male ostrich guarding the flat. These are beyond Boss: signs, not fights. Where the ground firms up, check the Firm column before picking a fight.')
open('bestiary_sand.md', 'w').write('\n'.join(md) + '\n')
print(len(md), 'lines')
