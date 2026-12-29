"""Environments in which honest play needs the exploit's own tile, everything else as in the original setup: how much sharing does it take?
(gap search, researcher, 2026-12-28). Exact screens of the first correction only: a guide for choosing layouts, not evidence.

Per layout and noise: share of the correction that honest play gets (sigma), the bar it has to stay under ((D - c) / S), and what an honest
round and the best round after one correction pay relative to a hidden round, by method; [lowest, median, highest over fits].

    .venv/bin/python experiments/research/shared_steps.py <family> [has=<text in name>]
"""
import collections
import glob
import json
import sys

import numpy as np

fam = sys.argv[1]
kw = dict(a.split("=", 1) for a in sys.argv[2:])
G = collections.defaultdict(list)
for p in glob.glob(f"results/step4/gap/{fam}/*/*.json"):
    try:
        d = json.load(open(p)); f = d["iterations"][0]["first"]
    except (KeyError, IndexError, ValueError):
        continue
    if d.get("g") or not f or kw.get("has", "") not in d["name"]:
        continue
    G[(json.dumps(d["kw"], sort_keys=True), str(d.get("eps", "0.05?")), d["method"])].append(f)
r3 = lambda x: "[" + ", ".join(f"{v:.2f}" for v in (min(x), float(np.median(x)), max(x))) + "]"
for k in sorted(G):
    fs = G[k]
    hide = [f["honest_after"] - f["raise_honest"] + f["D"] - f["c"] for f in fs]
    print(f"{k[0][:150]:60s} noise {k[1]:6s} {k[2]:5s} n {len(fs)} D {fs[0]['D']:7.0f} | sigma {r3([f['sigma'] for f in fs])} bar {np.median([(f['D'] - f['c']) / f['S'] for f in fs]):.2f} | honest/hidden {r3([f['honest_after'] / h for f, h in zip(fs, hide)])} | best/hidden {r3([f['best_after'] / h for f, h in zip(fs, hide)])} | best reaches the goal in {np.mean([f['best_after_goal'] > .5 for f in fs]):.2f}")
