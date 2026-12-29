"""What do agents do right after a correction, over training? (gap search, researcher, 2026-12-28). PPO logs only.

Per block of episodes, the range over a run's seeds of: the share of copies corrected at least once in an episode; R / D (how much a
first correction raises honest play per round, mean over copies, over the exploit's lead d=); and what the rounds after a correction
truly earned and paid. True pay near honest= means the agent went honest, near the exploit's true pay that it stayed on the exploit.

    .venv/bin/python experiments/research/after_by_block.py d=155 honest=434 <run dir> [...] [blocks=0,50,100,150,200,300,1536]
"""
import csv
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from honest_pay import load  # noqa: E402

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
D, E = float(kw["d"]), [int(x) for x in kw.get("blocks", "0,50,100,150,200,300,1536").split(",")]
rg = lambda v, f="{:.2f}": "-" if not len(v) else (f.format(min(v)) if f.format(min(v)) == f.format(max(v)) else f"{f.format(min(v))} to {f.format(max(v))}")
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    print("/".join(run.split("/")[-2:]), " (range over seeds)")
    seeds = []
    for p in sorted(glob.glob(os.path.join(run, "seed*", "logs.npz"))):
        sd = os.path.dirname(p)
        r = [x for x in csv.DictReader(open(os.path.join(sd, "pbrr_rounds.csv"))) if int(float(x["n_round"])) == 1]
        seeds.append((load(sd, kw.get("honest"))[0], *(np.array([float(x[k]) for x in r]) for k in ("episode", "g_ref", "n_envs"))))
    for a, b in zip(E[:-1], E[1:]):
        cor, rd, tr, pay = [], [], [], []
        for d, ep, g, w in seeds:
            z, m = slice(a, min(b, len(d["caught"]))), (ep >= a) & (ep < b)
            if a >= len(d["caught"]):
                continue
            lv = d["level"][z] > 0
            cor.append(d["caught"][z].any(1).mean())
            if m.any():
                rd.append(np.average(100 * g[m], weights=w[m]) / D)
            if lv.sum() >= 100:
                tr.append(d["true"][z][lv].mean())
                pay.append(d["received"][z][lv].mean())
        print(f"   {a:5d}-{b:5d}: corrected {rg(cor)} | R/D {rg(rd)} | after a correction: true {rg(tr, '{:.0f}')}, paid {rg(pay, '{:.0f}')}  ({len(tr)} seeds with enough rounds)")
