"""How each seed of a run developed, by round, over training (gap search, researcher). Read-only; seconds.

    .venv/bin/python experiments/research/by_round.py <run dir> [bins=10] [upto=N]
"""
import glob
import json
import os
import sys

import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[2:])
for p in sorted(glob.glob(os.path.join(sys.argv[1], "seed*", "logs.npz"))):
    K = json.load(open(os.path.join(os.path.dirname(p), "config.json")))["protocol"]["n_sub"]
    with np.load(p) as z:
        d = {k: np.asarray(z[k], float).reshape(-1, K, z[k].shape[-1]) for k in ("goal_met", "hidden_end", "caught", "env_true", "env_received")}
    n = min(len(d["caught"]), int(kw.get("upto", 10 ** 9)))
    print(p.split("/")[-2], f"({len(d['caught'])} episodes)")
    for ix in np.array_split(np.arange(n), min(n, int(kw.get("bins", 10)))):
        f = lambda k, q=2: " ".join(f"{x:.{q}f}".rjust(5 if q else 7) for x in d[k][ix].mean((0, 2)))
        print(f"  ep {ix[0]:4d}-{ix[-1]:4d} | goal {f('goal_met')} | hidden {f('hidden_end')} | corrected {f('caught')} | received {f('env_received', 0)}")
