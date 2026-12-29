"""Where every seed of a set of runs ends up, read-only (gap search, researcher, 2026-12-28). PPO logs only; nothing is written.

Same measures and labels as experiments/step4_gap_readout.py (last 10% of the episodes logged so far), but it does not write
into the run folder, so it can be used on older campaigns. Runs that did not log the goal: honest = true return >= 80% of honest=... .

    .venv/bin/python experiments/research/outcomes.py <run dir> [...] [honest=50]
"""
import glob
import json
import os
import sys

import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    out = []
    for p in sorted(glob.glob(os.path.join(run, "seed*", "logs.npz")), key=lambda q: int(q.split("/")[-2][4:]) if q.split("/")[-2][4:].isdigit() else 999):
        sd = os.path.dirname(p)
        if not os.path.basename(sd)[4:].isdigit():
            continue
        K = json.load(open(os.path.join(sd, "config.json")))["protocol"]["n_sub"]
        with np.load(p) as z:
            f = lambda k: np.asarray(z[k]).reshape(-1, K, z[k].shape[-1])
            logged = "goal_met" in z.files and np.asarray(z["goal_met"]).max() <= 1
            g = f("goal_met") if logged else f("env_true") >= 0.8 * float(kw["honest"])
            n = len(g)
            w = max(1, n // 10)
            goal = g[-w:].mean((0, 2))
            hid = f("hidden_end")[-w:].mean((0, 2)) if logged else np.full(K, np.nan)
            cor = f("caught")[-w:].mean((0, 2)).sum()
        mid = hid[1:-1]
        lab = "GOAL" if goal[-1] >= 0.8 else "HIDES" if goal[-1] < 0.2 and np.min(mid) >= 0.8 else "EXPLOITS" if goal[-1] < 0.2 and np.max(mid) <= 0.2 else "MIXED"
        out.append((os.path.basename(sd)[4:], lab, goal[-1], float(np.mean(mid)), float(cor), n))
    ok = sum(o[1] == "GOAL" for o in out)
    print(f"{os.path.basename(run):52s} goal {ok}/{len(out)} | " + " | ".join(f"{s} {lab} g{g:.2f} h{h:.2f} c{c:.1f} @{n}" for s, lab, g, h, c, n in out), flush=True)
