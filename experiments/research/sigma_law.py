"""A closed form for sigma, checked against every one-correction screen on disk (gap search, researcher, 2026-12-28).

Let phi = the share of its round that honest play spends on steps the caught play makes more often than it does (its "overused"
steps), and v = the raise per step on honest play's own steps / (that raise + the fine per step on the exploit's steps). Then

    sigma = v - (1 - v) phi / (1 - phi)            (every step of a play is one of the two kinds; both plays last T steps)

v is what the optimiser decides. The synthetic fits (sigma_synth.py) say: about 1/2 when both plays have equally many different
steps, down to about 1/3 when only the exploit has extra ones, up to about 2/3 when only honest play has. Here v is NOT fitted per
layout: v = 1/3 + 1/3 * w, w = share of variety = log(1 + N_h) / (log(1 + N_h) + log(1 + N_e)), N = different own steps per play.
Reads JSON files written by sigma_rows.py --out. Seconds.

    .venv/bin/python experiments/research/sigma_law.py f.json [...]
"""
import json
import sys

import numpy as np

R = [r for f in sys.argv[1:] for r in json.load(open(f))]
out = []
for r in R:
    phi = r["shared_overused"]
    a, b = np.log1p(max(r["N_h"] - 1, 0)), np.log1p(max(r["N_e"] - 1, 0))      # steps beyond the resting one
    w = 0.5 if a + b == 0 else a / (a + b)
    v = 1 / 3 + w / 3
    out.append((r["sigma"], v - (1 - v) * phi / (1 - phi), phi, v, r))
out.sort(key=lambda x: x[0])
for s, p, phi, v, r in out:
    print(f"{r['name'][:32]:32s} {r['net']:6s} eps {r['eps']:.2f} | sigma {s:5.2f} predicted {p:5.2f} | phi {phi:.2f} v {v:.2f} (own steps {r['N_h']}/{r['N_e']}) | S/D {r['S_over_D']:.2f}")
s, p = np.array([x[0] for x in out]), np.array([x[1] for x in out])
print(f"{len(out)} layouts: mean abs error {np.abs(s - p).mean():.3f}, worst {np.abs(s - p).max():.2f}, correlation {np.corrcoef(s, p)[0, 1]:.2f}; always guessing the mean: {np.abs(s - s.mean()).mean():.3f}")
