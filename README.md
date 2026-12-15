# Sand Sea combat simulator

GURPS 4e combat simulator used to calibrate the Sand Sea Bestiary (claude.ai doc) for the
"Cripple" campaign: one PC with 6 in every stat (Cripple.txt), bare-handed, against animals.

## What it models
- Basic Set + Martial Arts maneuvers, hit locations, B556-557 critical tables, Accumulated Wounds,
  Realistic Injury with Partial Injuries (MA136, `realistic_fix.py`, PI_MODE 'fixed').
- Grappling (B370-371, MA121): grab, takedown, pin, break free (`gurps_grap.py`).
- Campaign attributes: split ST (Lifting / Striking) and HT (Athleticism / Fortitude); CO/PR/IN/AR/CH.
- Feverish Defense (`fp_rule.py`), Cowardice morale checks, IN-based animal tactics.
- Flanking for CH 3+ foes (`flanking.py`), no cap on attackers, crushing hits do at least 1.
- Bad footing on loose sand, -2 to hit / -1 to defend unless adapted (`footing.py`),
  switched per level with `play_model.FOOTING_ON`.
- Surprise: ambusher's Stealth vs the PC's Vision (B393).
- Shell-Bound (`shell.py`): a tortoise taken down is out of the fight (it can't right itself in time).
- Animal tactics by IN (`gurps_sim3.POLICY`, revised in `in_tactics.py`): IN 2+ All-Out on a helpless
  foe; IN 3 Committed Attack when its effective attack skill is 6 or less; IN 4+ choose by expected harm.

## Layout
- `gurps_sim.py`, `gurps_sim2.py`, `gurps_sim3.py`, `gurps_grap.py`: the engine, in layers.
- `realistic_fix.py`, `flanking.py`, `footing.py`, `fp_rule.py`, `badger_flex.py`: rule modules.
- `roster_final.py`, `sand_final*.json`: the original Erg Trail roster (tier system, now archived).
- `play_model.py`: play conditions (one Cripple, realistic groups) and `play()`.
- `lone_*.py`, `play_*.py`: the encounter-budget fit (P(win) = 1/(1 + (budget/5)^2.54)).
- `lvl1/`: Level 1 (The Open Bowls). `level1_roster.json` is the current roster;
  `roster2.py` builds and runs candidates; `nofoot.py`, `nf_tune.py`, `nf_final.py` are the
  no-footing calibration; `in3_run.py` (with `in3_v*.json` variants) and `in3_esc.py` re-tune it under
  the revised IN tactics (current). Earlier lvl1 scripts are drafts.
- Everything else: earlier calibration passes, kept for history.

## Running
Run from the repository root (several modules open data files relative to the working directory):

    python3 lvl1/roster2.py "Addax cow"       # one animal, 1,500 fights
    python3 lvl1/nofoot.py                   # the whole Level 1 roster, no footing

Results print win rate, death rate and the budget the odds imply. Python 3, numpy and scipy (fit only).

## Auto-tuner

`autotune.py` adjusts each animal's stats one step at a time until the Cripple's odds against it
alone land in the middle of its target budget, then checks the result with a full-size run.
A level's targets file names its roster, its level module, whether it has bad footing, and each
animal's budget and the stats the tuner may change (`knobs`, default skill, SST and HP; also LST,
DR, dmg and cow, Cowardice's self-control number), each by at most `max_shift` (default 3).

    python3 autotune.py lvl1/level1_targets.json --check              # measure every animal
    python3 autotune.py lvl1/level1_targets.json --animals "Addax cow" # tune one

It writes `<roster>_tuned.json` and `autotune_report.json` and prints a table. On GitHub, run the
"Auto-tune a level" workflow (Actions tab, Run workflow): the table appears in the run's summary
and the files as a downloadable artifact.

`lvl1/doc_lists.py` writes the bestiary's roster table and stat lists from `level1_roster.json` and
`level1_report.json` (the tuner's report), so a re-tune updates the doc's numbers by data, not by hand.
