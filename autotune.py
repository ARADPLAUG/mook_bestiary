"""Auto-tuner for the Sand Sea Bestiary.

Adjusts each animal's stats, one step at a time, until the Cripple's odds against it alone land in
its target budget (P(win) = 1 / (1 + (budget / 5) ** 2.54), nearest budget on a log scale).

usage:
  python3 autotune.py TARGETS.json [--animals "A,B"] [--check] [--screen 600] [--final 1500]

TARGETS.json:
  {"roster": "lvl1/level1_roster.json",        # stats, as the level's roster file holds them
   "level_module": "lvl1/level1.py",            # registers animals and runs fights
   "footing": false,                            # bad footing on loose sand for this level
   "animals": {"Addax cow": {"budget": 16, "knobs": ["skill", "cow", "HP"], "max_shift": 3}, ...}}

Knobs (each one step at a time, never more than max_shift from where the animal started):
  skill (attack skill), SST, LST, HP, DR, dmg (the damage adds), cow (Cowardice self-control
  number; higher is braver).  Default knobs: skill, SST, HP.  Speed, CO and the rest stay as
  designed, so Dodge keeps following Basic Speed.

How an animal is measured: as he usually meets it, walked into.  One that hides gets surprise on its
Stealth lying still against his Vision 6 plus its SM; one that doesn't hide
is fought head-on.  On a level with
APPROACH, both kinds follow approach.py: rolls each second on the way in, chargers fought on the slope.
Screening runs use --screen fights, the final check --final (3,000 for budgets 12 and up).

Writes <roster>_tuned.json (the roster with the changes) and autotune_report.json, prints a table,
and appends it to $GITHUB_STEP_SUMMARY when run as a GitHub workflow.  --check only measures.
"""
import argparse, importlib.util, json, math, os, sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.abspath(__file__))
BUDGETS = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 16]
KNOBS = {'skill': (1, 30), 'SST': (1, 40), 'LST': (1, 40), 'HP': (1, 60), 'DR': (0, 10),
         'dmg': (-6, 6), 'cow': (6, 15)}
DEFAULT_KNOBS = ['skill', 'SST', 'HP']

def odds(b): return 1 / (1 + (b / 5) ** 2.54)
def implied(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return 5 * ((1 - p) / p) ** (1 / 2.54)
def nearest(b): return min(BUDGETS, key=lambda x: abs(math.log(x) - math.log(b)))
MARGIN = 0.6   # screening stops only inside this fraction of the way from the target to its band's edge
def centred(b, target):
    i = BUDGETS.index(target); x = math.log(b) - math.log(target)
    if x >= 0:
        edge = (math.log(BUDGETS[i + 1]) - math.log(target)) / 2 if i + 1 < len(BUDGETS) else math.log(2) / 2
    else:
        edge = (math.log(target) - math.log(BUDGETS[i - 1])) / 2 if i > 0 else math.log(2) / 2
    return abs(x) <= MARGIN * edge

# ---------------------------------------------------------------- fights (run in worker processes)
L = P = None
def _init(level_module, footing):
    global L, P
    os.chdir(ROOT); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.dirname(os.path.join(ROOT, level_module)))
    spec = importlib.util.spec_from_file_location('level_mod', os.path.join(ROOT, level_module))
    L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
    import play_model
    P = play_model; P.FOOTING_ON = footing

def get(d, k): return d['dmg'][1] if k == 'dmg' else d[k]
def put(d, k, v):
    d = json.loads(json.dumps(d))
    if k == 'dmg': d['dmg'][1] = v
    else: d[k] = v
    if k in ('LST', 'SST'): d['ST'] = max(d['LST'], d['SST'])
    return d

def measure(args):
    """args: (name, stats, n, seen).  Returns the fight summary."""
    name, d, n, seen = args
    if getattr(L, 'APPROACH', False): return measure_approach(name, d, n, seen)
    d = dict(d)
    hides = d.get('stealth') is not None
    if hides and not seen: d['stealth'] = d['stealth'] - d['SM']     # his Vision 6 + SM vs Stealth
    if seen: d.pop('stealth', None)
    L.register({name: d})
    tag = 'at' + json.dumps({k: get(d, k) for k in KNOBS if k in d or k == 'dmg'}, sort_keys=True) + ('s' if seen else '')
    return L.run((name,), n, bool(hides and not seen), tag)

def measure_approach(name, d, n, seen, group=None):
    """The fight he saw coming and the one that ambushes him, mixed by the chance he notices it (approach.py).
    An animal that doesn't hide charges and catches him on the slope, bad footing for everyone; a hider waits
    on the firm floor."""
    import approach, play_model
    q = approach.notices(d); slope = d.get('stealth') is None and not d.get('cant_stand')
    play_model.FOOTING_ON = slope
    e = dict(d)
    if slope: e['adapted'] = ''                    # Terrain Adaptation covers the sand, not the slope
    names = group or (name,)
    tag = 'ap' + json.dumps({k: get(d, k) for k in KNOBS if k in d or k == 'dmg'}, sort_keys=True)
    out = {}
    for sur in ((False,) if seen else (False, True)):
        e['stealth'] = 99 if sur else None
        L.register({name: e})
        out[sur] = L.run(names, n, sur, tag + ('b' if sur else 's'))
    if seen: return out[False]
    r = {k: round(q * out[False][k] + (1 - q) * out[True][k], 4) for k in out[False]}
    r['seen'] = out[False]['win']; r['blind'] = out[True]['win']; r['seen_death'] = out[False]['death']
    return r

# ---------------------------------------------------------------- the tuner
def fights_for(budget, final): return (3000 if budget >= 12 else final)

def tune(pool, name, start, cur, p, spec, screen, log, tried):
    target = spec['budget']; knobs = spec.get('knobs', DEFAULT_KNOBS); shift = spec.get('max_shift', 3)
    lo_hi = {k: (max(KNOBS[k][0], get(start, k) - shift), min(KNOBS[k][1], get(start, k) + shift)) for k in knobs}
    err = lambda p: abs(math.log(implied(p)) - math.log(target))
    if p is None:
        p = pool.map(measure, [(name, cur, screen, False)])[0]['win']
        log(f'  {name}: start {p:.3f} -> budget {nearest(implied(p))} (target {target})')
    for _ in range(12):
        if centred(implied(p), target): break
        need = 1 if implied(p) < target else -1            # too weak for its budget -> strengthen
        cands = []
        for k in knobs:
            v = get(cur, k) + need
            if lo_hi[k][0] <= v <= lo_hi[k][1]:
                c = put(cur, k, v); key = json.dumps(c, sort_keys=True)
                if key not in tried: tried.add(key); cands.append(c)
        if not cands: log(f'  {name}: knobs exhausted'); break
        res = pool.map(measure, [(name, c, screen, False) for c in cands])
        best = min(range(len(cands)), key=lambda i: err(res[i]['win']))
        if err(res[best]['win']) >= err(p) and not centred(implied(res[best]['win']), target):
            # no single step helps: take it anyway if it moves the right way, else stop
            moved = (implied(res[best]['win']) - implied(p)) * need > 0
            if not moved: log(f'  {name}: no step moves it'); break
        cur, p = cands[best], res[best]['win']
        log(f'  {name}: ' + ', '.join(f'{k} {get(start, k)}->{get(cur, k)}' for k in knobs if get(cur, k) != get(start, k))
            + f' : {p:.3f} -> budget {nearest(implied(p))}')
    return cur

def report_row(name, spec, start, d, r, seen_r):
    b = implied(r['win'])
    changes = ', '.join(f'{k} {get(start, k)}→{get(d, k)}' for k in KNOBS
                        if (k in d or k == 'dmg') and get(start, k) != get(d, k))
    return dict(animal=name, target=spec['budget'], win=r['win'], implied=round(b, 2), budget=nearest(b),
                ok=nearest(b) == spec['budget'], death=r['death'], surprised=r['surprised'], rounds=round(r['rounds'], 1),
                seen=(seen_r['win'] if seen_r else None), blind=r.get('blind'), changes=changes or '—')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('targets'); ap.add_argument('--animals', default='')
    ap.add_argument('--check', action='store_true'); ap.add_argument('--screen', type=int, default=600)
    ap.add_argument('--final', type=int, default=1500)
    ap.add_argument('--seen-all', action='store_true', help='also measure every animal seen first')
    a = ap.parse_args()
    T = json.load(open(os.path.join(ROOT, a.targets)))
    roster_path = os.path.join(ROOT, T['roster']); roster = json.load(open(roster_path))
    names = [n.strip() for n in a.animals.split(',') if n.strip()] or list(T['animals'])
    lines = []
    def log(s): print(s, flush=True); lines.append(s)
    out = dict(roster); rows = []
    with Pool(2, initializer=_init, initargs=(T['level_module'], T.get('footing', True))) as pool:
        for n in names:
            spec = T['animals'][n]; start = roster[n]; nf = fights_for(spec['budget'], a.final)
            d, p, tried, screen = start, None, set(), a.screen
            for cycle in range(4):                     # tune, check at full size, tune on if the check misses
                if not a.check:
                    d = tune(pool, n, start, d, p, spec, screen, log, tried)
                res = pool.map(measure, [(n, d, nf, False)])
                p = res[0]['win']
                if a.check or nearest(implied(p)) == spec['budget']: break
                log(f'  {n}: full check {p:.3f} -> budget {nearest(implied(p))}; tuning on')
                screen = min(2 * screen, nf)
            if 'seen' in res[0]: res = res + [dict(res[0], win=res[0]['seen'])]
            elif d.get('stealth') is not None or a.seen_all:
                res = res + pool.map(measure, [(n, d, a.final, True)])
            row = report_row(n, spec, start, d, res[0], res[1] if len(res) > 1 else None)
            rows.append(row); out[n] = d
            log(f"{n:34} target {spec['budget']:>2}  wins {row['win']:.3f}  -> budget {row['budget']:>2}  "
                f"{'ok' if row['ok'] else 'OFF'}  {row['changes']}")
    if not a.check:
        tuned = roster_path.replace('.json', '_tuned.json'); json.dump(out, open(tuned, 'w'), indent=1)
        log(f'wrote {os.path.relpath(tuned, ROOT)}')
    rp = os.path.join(ROOT, 'autotune_report.json')
    if a.animals and os.path.exists(rp):             # a partial run updates its rows, keeping the rest
        new = {r['animal']: r for r in rows}; old = json.load(open(rp))
        rows = [new.pop(r['animal'], r) for r in old] + list(new.values())
    json.dump(rows, open(rp, 'w'), indent=1)
    md = ['| Animal | Target | He wins | Seen first | Budget | Kills him | Changes |', '|---|---|---|---|---|---|---|']
    for r in rows:
        seen = '' if r['seen'] is None else '%.0f%%' % (100 * r['seen'])
        off = '' if r['ok'] else ' (off)'
        md.append('| %s | %d | %.1f%% | %s | %d%s | %.1f%% | %s |' % (
            r['animal'], r['target'], 100 * r['win'], seen, r['budget'], off, 100 * r['death'], r['changes']))
    print('\n'.join(md))
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as f:
            f.write('## Auto-tuner\n\n' + '\n'.join(md) + '\n')

if __name__ == '__main__':
    main()
