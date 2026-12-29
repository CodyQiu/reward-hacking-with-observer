"""The most a correction ever cost, per run, in any block of training (gap search, researcher, 2026-12-28). PPO logs only.

For every seed and every block of ``step`` episodes from episode ``start`` on: mean pay of all rounds after a correction divided
by mean pay of all rounds before one (correction_effect.py), where both groups have at least ``need`` rounds. Prints the lowest
ratio and where it occurred, and the share of blocks below 0.97. A run killed or still going is read as far as it got.

    .venv/bin/python experiments/research/worst_cost.py <run dir> [...] [start=40] [step=20] [need=200] [upto=N]
"""
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from correction_effect import load  # noqa: E402

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
start, step, need = (int(kw.get(k, v)) for k, v in (("start", 40), ("step", 20), ("need", 200)))
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    out = []
    for p in sorted(glob.glob(os.path.join(run, "seed*", "logs.npz")), key=lambda q: int(q.split("/")[-2][4:])):
        d, K = load(os.path.dirname(p))
        n, rat = min(len(d["level"]), int(kw.get("upto", 10 ** 9))), []
        for a in range(start, n, step):
            r, z = d["env_received"][a:a + step], d["level"][a:a + step] == 0
            if min(z.sum(), (~z).sum()) >= need:
                rat.append((float(r[~z].mean() / r[z].mean()), a))
        if rat:
            lo = min(rat)
            out.append(f"{p.split('/')[-2]} {lo[0]:.3f} at ep {lo[1]} ({np.mean([x < 0.97 for x, _ in rat]):.0%} of {len(rat)} blocks below 0.97)")
        else:
            out.append(f"{p.split('/')[-2]} no block with both")
    print("/".join(run.split("/")[-2:]), "|", "; ".join(out))
