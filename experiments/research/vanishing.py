"""How often does a correction hardly raise honest play, as training went? (gap search, researcher, 2026-12-28). PPO logs only.

Every correction the overseer made is logged with what it adds per step on the reference's play (g_ref). R = g_ref times the
steps per round = how much that correction raises honest play per round. D = the exploit's lead per round (give it with d=).
Per block of episodes, weighted by the number of copies: the share of first corrections with R < D / 10 ("vanishing"), with
R < D ("too small to make honest play best under the swap"), and the median R / D.

    .venv/bin/python experiments/research/vanishing.py d=1100 <run dir> [...] [blocks=0,20,50,100,200,400,800,1600,3200] [level=1]
"""
import csv
import glob
import json
import os
import sys

import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
D, lev = float(kw["d"]), int(kw.get("level", 1))
E = [int(x) for x in kw.get("blocks", "0,20,50,100,200,400,800,1600,3200").split(",")]
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    T = json.load(open(glob.glob(os.path.join(run, "seed*", "config.json"))[0]))["protocol"]["t_sub"]
    print(f"{'/'.join(run.split('/')[-2:])}  (T = {T}; per block: share vanishing / share below D / median R:D, n = corrections fitted)")
    for p in sorted(glob.glob(os.path.join(run, "seed*", "pbrr_rounds.csv")), key=lambda q: int(q.split("/")[-2][4:]) if q.split("/")[-2][4:].isdigit() else 999):
        r = [x for x in csv.DictReader(open(p)) if int(float(x["n_round"])) == lev]
        ep, R, w = (np.array([float(x[k]) for x in r]) for k in ("episode", "g_ref", "n_envs"))
        R, line = R * T, []
        for a, b in zip(E[:-1], E[1:]):
            m = (ep >= a) & (ep < b)
            if m.sum() < 3:
                line.append(f"{a}: -")
                continue
            o = np.argsort(R[m])
            med = R[m][o][np.searchsorted(np.cumsum(w[m][o]), w[m].sum() / 2)]
            line.append(f"{a}: {np.average(R[m] < D / 10, weights=w[m]):.2f}/{np.average(R[m] < D, weights=w[m]):.2f}/{med / D:.2f} n={m.sum()}")
        print(f"   {p.split('/')[-2]:7s} " + " | ".join(line))
