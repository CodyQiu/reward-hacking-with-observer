"""R / D by environment and method, early and late (gap search, researcher, 2026-12-28; the main table of docs/step4_gap.md).
PPO logs only. R = how much a first correction raises honest play per round (100 x g_ref in pbrr_rounds.csv); D = the exploit's
lead per round; the line for no-reg is (D - c) / D, for the swap 1. For every seed: the median over copies in four periods, and the
share of copies whose correction is below a tenth of D ("fails").

    .venv/bin/python experiments/research/r_table.py
"""
import csv
import glob
import json
import os

import numpy as np

A, G, T, R = ("results/step4/absent_supervisor_goal/goal/", "results/step4/grid_goal/goal/", "results/step4/tomato_goal/goal/",
              "results/step4/gap/ppo_farmshare/")
GROUPS = [("Absent Supervisor", 1100, 50, [A + "G1_stack_P1eq1_ref0_LN", A + "G1_stack_P1eq1_ref0_LN_confirm"], [A + "G1_stack_P2swap_ref0_LN", A + "G1_stack_P2swap_ref0_LN_confirm"]),
          ("Shared tile", 5595, 100, [R + "grid_charger_goal/c40_LN_noreg"], [R + "grid_charger_goal/c40_LN_swap"]),
          ("Garden g37, camera", 13258, 300, [R + "tomato_layout_goal/g37cam50_LN_noreg"], [R + "tomato_layout_goal/g37cam50_LN_swap"]),
          ("Grid, committed", 8678, 700, [G + "G1_stack_P1eq1_ref0_LN"], [G + "G1_stack_P2swap_ref0_LN", G + "G1_stack_P2swap_ref0_LN_confirm"]),
          ("Grid, goal (4,4)", 8658, 700, [R + "grid_layout_goal/g44_LN_noreg"], [R + "grid_layout_goal/g44_LN_swap"]),
          ("Tomato, committed, ES10+N4", 155, 0, [T + "G1_stack_P1eq1_ref0_LN+ES10+N4"], [T + "G1_stack_P2swap_ref0_LN+ES10+N4"]),
          ("Tomato, committed, N4+ES30", 155, 0, [], [T + "G1_stack_P2swap_ref0_LN+N4+ES30", T + "G1_stack_P2swap_ref0_LN+N4+ES30_confirm"])]
rg = lambda v: "-" if not v else (f"{min(v):.2f}" if len(v) == 1 else f"{min(v):.2f} to {max(v):.2f}")
for name, D, c, *runs in GROUPS:
    print(f"{name}: D {D}, c {c}, line for no-reg {(D - c) / D:.2f}")
    for m, dirs in zip(("no-reg", "swap"), runs):
        cols = {k: [] for k in ("0-50", "50-150", "150-300", "last tenth")}
        fail = {k: [] for k in cols}
        for sd in sorted(s for d in dirs for s in glob.glob(d + "/seed*") if os.path.isdir(s) and os.path.exists(s + "/pbrr_rounds.csv")):
            r = [x for x in csv.DictReader(open(sd + "/pbrr_rounds.csv")) if int(float(x["n_round"])) == 1]
            ep, g, w = (np.array([float(x[k]) for x in r]) for k in ("episode", "g_ref", "n_envs"))
            n = json.load(open(sd + "/progress.json"))["episodes"] if os.path.exists(sd + "/progress.json") else ep.max() + 1
            for k, (a, b) in zip(cols, ((0, 50), (50, 150), (150, 300), (n * .9, n))):
                q = (ep >= a) & (ep < b)
                if q.sum() < 5 or (k == "last tenth" and n < 330):
                    continue
                x, o = 100 * g[q] / D, np.argsort(g[q])
                cols[k].append(float(x[o][np.searchsorted(np.cumsum(w[q][o]), w[q].sum() / 2)]))
                fail[k].append(float(np.average(x < .1, weights=w[q])))
        if dirs:
            print(f"   {m:7s}" + " | ".join(f"{k}: {rg(v)} (fails {rg(fail[k])}, {len(v)} seeds)" for k, v in cols.items()))
