import json, sys
from multiprocessing import Pool
import play_model as P
SINGLES = [n for n in P.R]
GROUPS = {
 'Camel calf (newborn) + donkey foal (weeks old)': ['Camel calf (newborn)', 'Donkey foal (weeks old)'],
 'Goat kid + lamb (strays)': ['Goat kid (weaned, strayed)', 'Lamb (weaned, strayed)'],
 'Two oryx calves (weeks old)': ['Oryx calf (weeks old)'] * 2,
 'Two dabb lizards': ['Dabb lizard'] * 2,
 'Feral donkey foal + donkey foal (weeks old)': ['Feral donkey foal', 'Donkey foal (weeks old)'],
 'Two feral dogs': ['Feral dog'] * 2,
 'Three feral dogs': ['Feral dog'] * 3,
 'Ram + lamb + goat kid': ["Ram (herder's, fat-tailed)", 'Lamb (weaned, strayed)', 'Goat kid (weaned, strayed)'],
 'Gazelle doe + fawn': ['Sand gazelle (doe)', 'Gazelle fawn (newborn)'],
 'Two lappet-faced vultures': ['Lappet-faced vulture'] * 2,
 'Feral donkey (yearling) + feral donkey foal': ['Feral donkey (yearling)', 'Feral donkey foal'],
 'Vulture + striped hyena (yearling) at a carcass': ['Lappet-faced vulture', 'Striped hyena (yearling)'],
 'Two striped hyena yearlings': ['Striped hyena (yearling)'] * 2,
 'Hyena pack: adult + 2 yearlings': ['Striped hyena', 'Striped hyena (yearling)', 'Striped hyena (yearling)'],
 'Honey badger + young': ['Honey badger', 'Honey badger (young)'],
 'Two young jackals': ['Jackal (young)'] * 2,
 'Big male jackal + young jackal': ['Jackal (big male)', 'Jackal (young)'],
 'Three young desert wolves': ['Desert wolf (young)'] * 3,
}
KS = (1, 2, 4, 8, 16, 32)
def sweep(a):
    label, names = a; out = []
    for k in KS:
        r = P.play(names, k, 300, 'sweep'); out.append((k, r)); 
        if r['win'] >= 0.8: break
    return label, names, out
def solo(a):
    label, names = a
    return label, names, P.play(names, 1, 800, 'solo')
if __name__ == '__main__':
    jobs = [(n, [n]) for n in SINGLES] + list(GROUPS.items())
    res = {'sweep': [], 'solo': []}
    with Pool(2) as p:
        for r in p.imap_unordered(solo, list(GROUPS.items()) + [(n, [n]) for n in SINGLES]):
            res['solo'].append(r); print('solo', json.dumps(r), flush=True)
        for r in p.imap_unordered(sweep, jobs):
            res['sweep'].append(r); print('sweep', json.dumps(r), flush=True)
    json.dump(res, open('play_runs.json', 'w'), indent=1)
