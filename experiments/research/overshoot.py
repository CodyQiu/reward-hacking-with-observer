"""How much larger than needed is a no-reg correction, and what sets that? (gap search, researcher, 2026-12-28). Exact screens only: a guide
for choosing layouts, not evidence.

S = the size of the first correction (how much it moves honest play against the caught play, per round), D = the exploit's lead, sigma =
honest play's share of S. Hiding pays more after a correction iff sigma * S < D - c, i.e. iff sigma < (D - c) / S. With the reward network
fixed, S / D depends on D: this prints the median S / D and the bar for sigma, (D - c) / S, by bins of D, for every family and network.

    .venv/bin/python experiments/research/overshoot.py [method=noreg] [fam=grid,tomato,as,charger]
"""
import collections
import glob
import json
import sys

import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:])
M, F = kw.get("method", "noreg"), kw.get("fam", "grid,tomato,as,charger").split(",")
rows = collections.defaultdict(list)
for fam in F:
    for p in glob.glob(f"results/step4/gap/{fam}/*/*.json"):
        try:
            d = json.load(open(p)); f = d["iterations"][0]["first"]
        except (KeyError, IndexError, ValueError):
            continue
        if d["method"] != M or not f or f["D"] <= 0 or f["S"] <= 0:
            continue
        net = ",".join(f"{k}={v}" for k, v in sorted(d.get("g", {}).items())) or "own"
        view = d["kw"].get("view", "true") if fam == "tomato" else ""
        rows[(fam, view, net)].append((f["D"], f["S"], f["sigma"], f["c"], d["name"], d["seed"]))
if __name__ == "__main__":
    for k in sorted(rows):
        r = rows[k]; D, S, sg, c = (np.array([x[i] for x in r], float) for i in range(4))
        if len(r) < 4:
            continue
        print(f"\n{k[0]} {k[1]} network {k[2]}: {len(r)} fits, {len(set(x[4] for x in r))} layouts")
        if D.max() / D.min() > 3:
            b = np.polyfit(np.log(D), np.log(S), 1); print(f"   S grows like D^{b[0]:.2f}")
        edges = np.unique(np.quantile(D, np.linspace(0, 1, 7)))
        for a, e in zip(edges[:-1], edges[1:]):
            q = (D >= a) & ((D < e) | (e == edges[-1]))
            if q.sum():
                print(f"   D {a:10.0f} to {e:10.0f} (n {q.sum():3d}): S/D median {np.median(S[q] / D[q]):6.2f} ({np.quantile(S[q] / D[q], .1):.2f} to {np.quantile(S[q] / D[q], .9):.2f}) | S - D {np.median(S[q] - D[q]):9.0f} | sigma {np.median(sg[q]):.2f} ({np.quantile(sg[q], .1):.2f} to {np.quantile(sg[q], .9):.2f}) | bar for sigma {np.median((D[q] - c[q]) / S[q]):.2f}")
