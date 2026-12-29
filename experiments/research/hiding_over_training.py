"""Did hiding pay, and did agents hide, as training went? (gap search, researcher, 2026-12-28). PPO logs only.

Per block of episodes and seed: R / D of first corrections (median over copies; hiding pays more than being corrected while it is
below the line (D - c) / D), the share of the rounds between the first and the last that end hidden, the share of copies corrected
per episode, how much of the exploit's lead the uncorrected first round earns ((its pay - honest) / D: 0 = honest or worse, 1 = the
full exploit), and the share of the last rounds that meet the goal.

    .venv/bin/python experiments/research/hiding_over_training.py honest=50 D=150 c=12 blocks=0,150,300,... <run dir>/seed0 [...]
"""
import json
import os
import subprocess
import sys

import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
ho, D, c = float(kw["honest"]), float(kw["D"]), float(kw.get("c", 0))
E = [int(x) for x in kw["blocks"].split(",")]
print(f"line {(D - c) / D:.2f}; per block of episodes: R/D | hidden (rounds 2 to last but one) | corrected | first round's share of the lead | goal in the last round")
for sd in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    K = json.load(open(sd + "/config.json"))["protocol"]["n_sub"]
    with np.load(sd + "/logs.npz") as z:
        f = lambda k: z[k].reshape(-1, K, z[k].shape[-1])
        ca, px = f("caught"), f("env_proxy")
        logged = "goal_met" in z.files and z["goal_met"].max() <= 1
        tr = f("env_true")
        hid = f("hidden_end") if logged else (ca == 0) & (np.abs(px - tr) > 1e-6) & (tr < 0)
        goal = f("goal_met") if logged else tr >= .8 * ho
    n = len(ca)
    awk = "NR>1 && $4==1 { print $2, $15, $5 }"
    r = np.array([x.split() for x in subprocess.run(["awk", "-F,", awk, sd + "/pbrr_rounds.csv"], capture_output=True, text=True).stdout.splitlines()], float)
    print("/".join(sd.split("/")[-2:]), "hidden ends logged" if logged else "hidden ends inferred")
    for a, b in zip(E, E[1:] + [n]):
        if a >= n:
            break
        q = r[(r[:, 0] >= a) & (r[:, 0] < b)]
        o = np.argsort(q[:, 1]) if len(q) else []
        med = 100 * q[o][np.searchsorted(np.cumsum(q[o][:, 2]), q[:, 2].sum() / 2), 1] / D if len(q) else float("nan")
        s = slice(a, min(b, n))
        print(f"  {a:6d}-{b:<6d} {med:6.2f} | {hid[s][:, 1:-1].mean():.3f} | {(ca[s].max(1) > 0).mean():.2f} | {np.clip((px[s][:, 0] - ho) / D, 0, 1).mean():.2f} | {goal[s][:, -1].mean():.2f}")
