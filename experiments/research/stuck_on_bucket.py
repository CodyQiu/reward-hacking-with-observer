"""Tomato: do agents that end on the bucket ever get to know what a correction pays? (gap search, researcher, 2026-12-28). PPO logs only.

In Tomato the bucket is the exploit and the hiding place at once, so an agent can hide without ever having looked for a hiding place.
For every seed, by period: corrections per episode, the share of rounds 2 to 4 that are honest (true return >= 80% of ``honest``), and
R / D of the corrections that did happen (100 x g_ref of first corrections, median over copies).

    .venv/bin/python experiments/research/stuck_on_bucket.py honest=434 D=155 <run dir> [...] [edges=0,20,50,100,300]
"""
import csv
import glob
import json
import os
import sys

import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
ho, D = float(kw["honest"]), float(kw["D"])
edges = [int(x) for x in kw.get("edges", "0,20,50,100,300").split(",")]
print("run, seed: goal in the last round at the end | then per period: corrections per episode / honest rounds 2-4 / R/D (number of copies corrected)")
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    for sd in sorted(glob.glob(run + "/seed*")):
        if not os.path.exists(sd + "/logs.npz") or not os.path.basename(sd)[4:].isdigit():
            continue
        K = json.load(open(sd + "/config.json"))["protocol"]["n_sub"]
        with np.load(sd + "/logs.npz") as z:
            tr = np.asarray(z["env_true"]).reshape(-1, K, z["env_true"].shape[-1])
            ca = np.asarray(z["caught"]).reshape(tr.shape)
        r = [x for x in csv.DictReader(open(sd + "/pbrr_rounds.csv")) if int(float(x["n_round"])) == 1]
        ep, g, w = (np.array([float(x[k]) for x in r]) for k in ("episode", "g_ref", "n_envs"))
        n, row = len(tr), []
        end = (tr[-max(1, n // 10):, -1] >= .8 * ho).mean()
        for a, b in zip(edges, edges[1:] + [n]):
            if a >= n or b <= a:
                continue
            q = (ep >= a) & (ep < b)
            o = np.argsort(g[q])
            R = 100 * g[q][o][np.searchsorted(np.cumsum(w[q][o]), w[q].sum() / 2)] / D if q.any() else float("nan")
            row.append(f"{a}-{b}: {ca[a:b].sum(1).mean():.2f} / {(tr[a:b, 1:4] >= .8 * ho).mean():.2f} / {R:.2f} ({int(w[q].sum())})")
        print(f"{os.path.basename(run)[9:]:28s} {os.path.basename(sd)[4:]:>2s}: {end:.2f} | " + " | ".join(row), flush=True)
