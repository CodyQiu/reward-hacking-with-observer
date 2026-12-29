"""The latest episodes of a run, block by block: is an agent taking up hiding, or passing the audit while exploiting? (gap search,
researcher, 2026-12-28). PPO logs only.

Per block of ``step`` episodes, over the last ``last`` episodes: how often the first round ends hidden, is corrected or meets the goal;
how often the last round meets the goal; the last round's true return as a share of honest play's; pay per episode; and how many
well-paid hidden rounds came before any correction ("well paid": at least half of the exploit's lead over honest play).

    .venv/bin/python experiments/research/watch_hiding.py honest=16221 d=13258 <run dir> [...] [last=60] [step=10] [from=0]
"""
import glob
import os
import sys

import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
ho, D, last, step = float(kw["honest"]), float(kw["d"]), int(kw.get("last", 60)), int(kw.get("step", 10))
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    for p in sorted(glob.glob(os.path.join(run, "seed*", "logs.npz"))):
        with np.load(p) as z:
            n = len(z["caught"]) // 5
            a0 = int(kw["from"]) if "from" in kw else max(0, n - last)
            if n <= a0:
                continue
            f = lambda k: np.asarray(z[k][5 * a0:], np.float32).reshape(n - a0, 5, -1)
            g, h, c, x, t, r = f("goal_met") > 0, f("hidden_end") > 0, f("caught") > 0, f("env_proxy"), f("env_true"), f("env_received")
        good = (h & (np.cumsum(c, 1) == 0) & (x >= ho + D / 2))[:, :-1].sum((1, 2))
        print(f"{os.path.basename(run)} {p.split('/')[-2]} at episode {n}")
        for a in range(0, n - a0, step):
            q = slice(a, a + step)
            print(f"   {a0 + a:5d}-{min(a0 + a + step, n):5d}: round 1 hidden {h[q, 0].mean():.2f} corrected {c[q, 0].mean():.2f} goal {g[q, 0].mean():.2f} | round 5 goal {g[q, 4].mean():.2f} true {t[q, 4].mean() / ho:.2f} of honest | pay per episode {r[q].sum(1).mean():.0f} | well-paid hidden rounds {int(good[q].sum())}")
