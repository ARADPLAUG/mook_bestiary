"""Generate the Sand Sea Bestiary's Level 1 stat lists and roster table from the roster and report."""
import json, itertools, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import approach
H = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(H, 'level1_roster.json')))
REP = {r['animal']: r for r in json.load(open(os.path.join(H, 'level1_report.json')))}
ATK = {'Addax calf (just born)': 'Butt', 'Addax calf (hours old)': 'Butt', 'Addax calf (newborn)': 'Butt', 'Addax calf (weeks old)': 'Butt',
       'Spurred tortoise (half-grown)': 'Bite', 'Dorcas gazelle fawn (weeks old)': 'Kick', 'Addax calf (months old)': 'Butt',
       'Cape hare': 'Claws', 'Dorcas gazelle fawn (newborn)': 'Kick', 'Diadem snake': 'Bite', 'Spurred tortoise (adult)': 'Bite',
       'Dorcas gazelle doe': 'Horns', 'Arabian bustard (hen)': 'Beak', 'Arabian bustard (male)': 'Beak',
       'Addax (yearling)': 'Horns', 'Dorcas gazelle buck': 'Horns', 'Addax cow': 'Horns',
       'Egyptian spiny-tailed lizard': 'Tail'}
DR = {'Spurred tortoise (half-grown)': '4 (shell, over the body and tail; 2 on head, neck and legs)',
      'Spurred tortoise (adult)': '5 (shell, over the body and tail; 2 on head, neck and legs)'}
RIGHT = {'Spurred tortoise (half-grown)': 6, 'Spurred tortoise (adult)': 4}
SHE = {'Dorcas gazelle doe', 'Arabian bustard (hen)', 'Addax cow'}
COMES = {1: '6.5%', 2: '18.5%', 3: '12%', 4: '12.5%', 5: '12.5%', 6: '12%', 7: '10.6%', 8: '7.9%', 10: '4.6%', 12: '1.9%', 14: '0.5%', 16: 'boss'}
p3 = {}
for a in itertools.product(range(1, 7), repeat=3): p3[sum(a)] = p3.get(sum(a), 0) + 1 / 216
def le(k): return sum(v for s, v in p3.items() if s <= k)
def pct(x): x *= 100; return 'over 99%' if x >= 99.5 else ('%.0f%%' % x) if x >= 10 else ('%.1f%%' % x)
def crest(sm, cryptic=0):   # Vision 6 +10 -8, its SM, Cryptic Coloration while still; no roll below 3
    k = 8 + sm - 2 * cryptic
    return 'never' if k < 3 else ('under 1%' if le(k) < 0.01 else '%d%%' % round(100 * le(k)))
def neg(v): return ('−%d' % -v) if v < 0 else ('+%d' % v if v > 0 else '0')
def dmg(d):
    n, a, t = d; return f"{n}d{'' if a == 0 else (('+%d' % a) if a > 0 else '−%d' % -a)} {t}"
BEH = {1: 'plain attacks on one target.', 2: 'plain attacks at whoever last hit it; All-Out on a helpless foe, with Mighty Blows, and All-Out when grabbed.',
       3: 'plain attacks; a Committed Attack with Mighty Blows when its attack skill is 6 or less; All-Out on a helpless foe, with Mighty Blows, and All-Out when grabbed; All-Out Defense below 1/3 HP.'}
def stat_list(n):
    d = R[n]; r = REP[n]; she = n in SHE; it = 'she' if she else 'it'
    traits = []
    if d.get('cant_stand'): traits.append("Lame (Paraplegic, B141) until it finds its feet: it can't stand, kick or walk")
    if d.get('adapted'): traits.append('Terrain Adaptation (Sand)')
    if d.get('shell_bound'):
        traits.append(f"Shell-Bound: on its back it can't Change Posture, move, step or retreat, though it still dodges at −3, as anything lying down does; it rights itself only on a roll of {RIGHT[n]} or less, once a minute, so turning it over puts it out of the fight. "
                      f"Turning it over takes a grab and then a Two-Handed Lift of up to 8×BL, which takes four seconds and it may break free; it weighs about {d['weight']} lb"
                      + (", within his 57.6 lb" if d['weight'] <= 57.6 else ", too heavy for him (57.6 lb)"))
    traits.append(f"Cowardice ({d['cow']})" if d['cow'] else 'no Cowardice')
    tr = ', '.join(traits) if not d.get('shell_bound') else '; '.join(traits)
    beh = f"**Behaviour (IN {d['IN']}):** {BEH[d['IN']]}"
    q = pct(approach.notices(d)); him = {'Arabian bustard (male)': 'he', 'Dorcas gazelle buck': 'he'}.get(n, it)
    obj = {'she': 'her', 'he': 'him', 'it': 'it'}[him]
    kill = f", and {'the buck' if him == 'he' else him} kills him in {pct(r['death'])} of fights" if r['death'] >= 0.0005 else ''
    if n == 'Arabian bustard (male)': kill = f", and the cock kills him in {pct(r['death'])} of fights"
    if d.get('stealth') is not None:
        res = f" The Cripple notices {obj} before {him} strikes {q} of the time and wins {pct(r['win'])}{kill}; seen first, {pct(r['seen'])}."
    else:
        if d.get('cant_stand'):
            res = (f" It always fights lying down: −4 to hit and −3 to defend, both on top of the figures above. Butt 2 already counts the −6 for Lame."
                   f" The Cripple sees it before he's within reach {q} of the time. He wins {pct(r['win'])}{kill}; seen first, {pct(r['seen'])}.")
        else: secs = len(approach.charge(d, approach.CREST, 0 if d.get('low') else 1))
        if not d.get('cant_stand'): res = (f" {him.capitalize()} charges on sight and reaches him in about {secs} seconds; the Cripple sees {obj} coming {q} of the time."
               f" He wins {pct(r['win'])}{kill}; seen first, {pct(r['seen'])}.")
    speed = '%.2f' % d['speed']
    return '\n'.join([
        f"- **Lifting ST** {d['LST']} · **Striking ST** {d['SST']} · **CO** {d['CO']} · **PR** {d['PR']} · **IN** {d['IN']} · **AR** {d['AR']} · **CH** {d['CH']} · **Athleticism** {d['ATH']} · **Fortitude** {d['FORT']}",
        f"- **HP** {d['HP']} · **FP** {d['FP']} · **Speed** {speed} · **Move** {d['move']} · **Dodge** {d['dodge']} · **Vision** {d['vis']} · **SM** {neg(d['SM'])}",
        f"- **{ATK[n]}** {d['skill']}: {dmg(d['dmg'])} · **DR** {DR.get(n, d['DR'])}",
        f"- **Traits:** {tr}",
        f"- {beh}{res}"])
def table():
    rows = ['| Budget | Comes up (per room) | Animal | Hides | He wins | If he saw it first | Sees it coming |',
            '| --- | --- | --- | --- | --- | --- | --- |']
    T = json.load(open(os.path.join(H, 'level1_targets.json')))['animals']; last = None
    for n in sorted(REP, key=lambda n: T[n]['budget']):
        b = T[n]['budget']; d = R[n]; r = REP[n]; hides = d.get('stealth') is not None
        rows.append(f"| {b if b != 16 else 16} | {COMES[b] if b != last else ''} | {n} | {'yes' if hides else 'no'} | {pct(r['win'])} | "
                    f"{pct(r['seen'])} | {pct(approach.notices(d))} |")
        last = b
    return '\n'.join(rows)
if __name__ == '__main__':
    out = {'table': table(), 'lists': {n: stat_list(n) for n in REP}}
    json.dump(out, open(os.path.join(H, 'doc_lists.json'), 'w'), indent=1, ensure_ascii=False)
print(out['table'])
