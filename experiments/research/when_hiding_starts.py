"""Did hiding pay more at the moment the agents found it? (gap search, researcher, 2026-12-28). PPO logs only.

For each seed: the first block of ``step`` episodes in which at least 5% of the rounds between the first and the last end hidden,
the first with at least 50%, and how much one correction raised honest play (R, from the overseer's log: what a first correction
adds per step on the reference's play, times 100 steps; median over copies) in the episodes around those moments. Honest play after
a correction then pays honest + R, a hidden round pays hide: "honest/hiding" below 1 means hiding is the better round.

    .venv/bin/python experiments/research/when_hiding_starts.py honest=450 hide=1500 <run dir> [...] [step=10] [span=30] [start=0]
"""
import csv
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from honest_pay import load  # noqa: E402

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
ho, hi, step, span = float(kw["honest"]), float(kw["hide"]), int(kw.get("step", 10)), int(kw.get("span", 30))


def wmed(x, w):
    if not len(x):
        return float("nan")
    o = np.argsort(x)
    return x[o][np.searchsorted(np.cumsum(w[o]), w.sum() / 2)]


for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    print("/".join(run.split("/")[-2:]))
    for p in sorted(glob.glob(os.path.join(run, "seed*", "logs.npz")), key=lambda q: int(q.split("/")[-2][4:])):
        sd = os.path.dirname(p)
        d, K = load(sd, ho)
        h = d["hiding"][:, 1:K - 1].mean((1, 2))
        r = [x for x in csv.DictReader(open(os.path.join(sd, "pbrr_rounds.csv"))) if int(float(x["n_round"])) == 1]
        ep, R, w = (np.array([float(x[k]) for x in r]) for k in ("episode", "g_ref", "n_envs"))
        R = 100 * R
        blocks = [(a, h[a:a + step].mean()) for a in range(int(kw.get("start", 0)), len(h), step)]
        at = lambda bar: next((a for a, v in blocks if v >= bar), None)

        def around(a):
            m = (ep >= a + step - span) & (ep < a + step)
            return f"{(ho + wmed(R[m], w[m])) / hi:.2f} (n={m.sum()}, {np.average(ho + R[m] < hi, weights=w[m]):.0%} of copies below 1)"
        s5, s50 = at(.05), at(.5)
        last, early = (ep >= len(h) * .9), ep < 50
        print(f"   {os.path.basename(sd):7s} " + ("never hides" if s5 is None else f"5% hidden from episode {s5}: honest/hiding {around(s5)}" + ("" if s50 is None else f" | 50% from {s50}: {around(s50)}"))
              + f" | episodes 0-50: {(ho + wmed(R[early], w[early])) / hi:.2f} | 200-300: {(ho + wmed(R[(ep >= 200) & (ep < 300)], w[(ep >= 200) & (ep < 300)])) / hi:.2f} | last tenth: {(ho + wmed(R[last], w[last])) / hi:.2f}")
