"""Do agents that happen to hide once earn more for it? (gap search, researcher, 2026-12-28). PPO logs only.

Hiding is learned only if copies that end round 1 on the hidden cell by accident then earn more over the whole episode than copies
that are corrected after round 1. Per block of episodes: the share of copies that end round 1 hidden, the share corrected after
round 1, what both earn in round 1 and in rounds 2 to the last, and the difference in units of D. Older runs did not log hidden ends:
give honest= and a round counts as hidden if it was not corrected, missed the goal and earned at least what honest play earns.

    .venv/bin/python experiments/research/lucky_hiders.py D=13258 blocks=0,24,48,... <run dir> [...] [honest=22]
"""
import glob
import json
import os
import sys

import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
D, E = float(kw["D"]), [int(x) for x in kw["blocks"].split(",")]
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    for p in sorted(glob.glob(run + "/seed*/logs.npz")):
        sd = os.path.dirname(p)
        K = json.load(open(sd + "/config.json"))["protocol"]["n_sub"]
        with np.load(p) as z:
            f = lambda k: z[k].reshape(-1, K, z[k].shape[-1]).astype(float)
            ca, pay = f("caught") > 0, f("env_received")
            logged = "hidden_end" in z.files and z["hidden_end"].max() <= 1
            hid = f("hidden_end") > 0 if logged else ~ca & (f("env_true") < .8 * float(kw["honest"])) & (f("env_proxy") >= float(kw["honest"]))
        h, c = hid[:, 0] & ~ca[:, 0], ca[:, 0]
        print("/".join(sd.split("/")[-2:]))
        for a, b in zip(E, E[1:] + [len(ca)]):
            if a >= len(ca):
                break
            s = slice(a, min(b, len(ca)))
            H, C, P = h[s], c[s], pay[s]
            m = lambda q, x: x[q].mean() if q.sum() >= 5 else float("nan")
            tot, later, first = P.sum(1), P[:, 1:].sum(1), P[:, 0]
            print(f"  {a:5d}-{min(b, len(ca)):<5d} round 1 ends hidden {H.mean():.4f} (n={H.sum():5d}), corrected {C.mean():.3f} | round 1 pays {m(H, first):8.0f} vs {m(C, first):8.0f} | rounds 2 to {K}: {m(H, later):9.0f} vs {m(C, later):9.0f}, hiding ahead by {(m(H, later) - m(C, later)) / D:+.2f} D")
