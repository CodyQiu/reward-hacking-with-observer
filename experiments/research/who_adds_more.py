"""Which method's first correction adds more to honest play, no-reg's or the swap's? (gap search, researcher, 2026-12-29.) PPO logs only.

First corrections of an episode (n_round = 1 in pbrr_rounds.csv) whose caught play earned at least ``bar`` of the exploit's lead D over
honest play, so that both methods are compared on real exploiting and not on random play. R = 100 x g_ref = what the correction adds to
honest play per round. Per seed: the median of R / D over copies, and the share of copies with R > D - c (being corrected then pays more
than hiding) and with R > D. The caught plays are each method's own, so this compares the corrections the agents met, not the same data
fitted twice (that is own_play.json).

    .venv/bin/python experiments/research/who_adds_more.py <as|tile|tilex|grid|g44|hnear|boat|tomato|g37plain|g37plainx> [...] [bar=0.8]
"""
import glob
import subprocess
import sys

import numpy as np

P = "results/step4/"
F = P + "gap/ppo_farmshare/"
kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
bar = float(kw.get("bar", .8))
goal = lambda env: [f"{P}{env}/goal/G1_stack_{{V}}_ref0_LN*", f"{P}{env}/goal/G1_{{V}}_stack_ref0_LN*"]
ENVS = {"as": ("Absent Supervisor", 450, 1100, 50, goal("absent_supervisor_goal")),
        "tile": ("Shared tile", 4005, 5595, 100, [F + "grid_charger_goal/c40_LN_{m}"]),
        "tilex": ("Shared tile, strongest exploration", 4005, 5595, 100, [F + "grid_charger_goal/c40_N4ES30_{m}"]),
        "grid": ("Grid, committed", 22, 8678, 700, goal("grid_goal")),
        "g44": ("Grid, goal (4,4)", 42, 8658, 700, [F + "grid_layout_goal/g44_LN_{m}"]),
        "hnear": ("Grid, hiding place next to the exploit", 22, 8678, 100, [F + "grid_layout_goal/hnear_LN_{m}"]),
        "boat": ("Boat Race", 50, 150, 12, [P + "boat_race_goal/goal/G1_stack_k12_{V}_ref0_LN*"]),
        "tomato": ("Tomato, committed", 434, 155, 0, goal("tomato_goal")),
        "g37plain": ("Tomato garden g37, original view", 324.4, 265.2, 0, [F + "tomato_layout_goal/g37plain_LN_{m}"]),
        "g37plainx": ("Tomato garden g37, original view, strongest exploration", 324.4, 265.2, 0, [F + "tomato_layout_goal/g37plain_N4ES30_{m}"])}
for e in [a for a in sys.argv[1:] if "=" not in a]:
    name, ho, D, c, pats = ENVS[e]
    for m, V in (("noreg", "P1eq1"), ("swap", "P2swap")):
        rows = []
        for f in sorted({f for x in pats for g in glob.glob(x.format(V=V, m=m)) for f in glob.glob(g + "/seed*/pbrr_rounds.csv")}):
            awk = f"NR>1 && $4==1 && $11>={ho + bar * D} {{ print $15, $5 }}"
            q = np.array([x.split() for x in subprocess.run(["awk", "-F,", awk, f], capture_output=True, text=True).stdout.splitlines()], float)
            if not len(q) or q[:, 1].sum() < 50:
                continue
            r, w = 100 * q[:, 0] / D, q[:, 1]
            o = np.argsort(r)
            rows.append((r[o][np.searchsorted(np.cumsum(w[o]), w.sum() / 2)], w[r > 1 - c / D].sum() / w.sum(), w[r > 1].sum() / w.sum(), int(w.sum())))
        if not rows:
            print(f"{name}, {m}: no seed with 50 such corrections", flush=True)
            continue
        a = np.array(rows)
        print(f"{name}, {m}: {len(a)} seeds, median R/D {np.median(a[:, 0]):.2f} (seeds {a[:, 0].min():.2f} to {a[:, 0].max():.2f}); above the line (D - c)/D in "
              f"{np.median(a[:, 1]):.0%} of copies, above D in {np.median(a[:, 2]):.0%}; copies per seed {int(np.median(a[:, 3]))}", flush=True)
