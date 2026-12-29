"""One line per trained agent: what honest play earned after a correction against what hiding earns, and where the agent ended
up (gap search, researcher, 2026-12-28; the PPO table of docs/step4_gap.md). Training logs only, over the last ``last`` share of the
episodes (default 10%), unless ``from``/``to`` give episodes.

  honest after   mean pay of rounds that were honest and came after a correction (n = how many; "-" below 20)
  hiding         mean pay of hiding rounds in the same episodes; if there are none, what the exploit in view paid minus ``c``
                 (c = the reward given up to end the round hidden, a property of the layout), marked *
  ratio          honest after / hiding: the characterization says no-reg hides if this is below 1
  outcome        share of copies honest in the last round; share of rounds 1..K-1 that hide

    .venv/bin/python experiments/research/pay_table.py <run dir> [...] [honest=450] [c=50] [last=0.1] [json=out.json]
"""
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from honest_pay import load  # noqa: E402

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
last, c, out = float(kw.get("last", 0.1)), float(kw["c"]) if "c" in kw else None, {}
f = lambda x: "-" if x is None else f"{x:.0f}"
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    print("/".join(run.split("/")[-3:]))
    for p in sorted(glob.glob(os.path.join(run, "seed*", "logs.npz")), key=lambda q: int(q.split("/")[-2][4:])):
        d, K = load(os.path.dirname(p), kw.get("honest"))
        n = len(d["received"])
        a, b = int(kw.get("from", n - max(1, int(n * last)))), min(n, int(kw.get("to", n)))
        cut = {k: v[a:b] for k, v in d.items()}
        pay = lambda m: float(cut["received"][m].mean()) if m.sum() >= 20 else None
        ho, hi = pay(cut["honest_after"]), pay(cut["hiding"])
        op = pay((cut["level"] == 0) & cut["caught"])
        star = hi is None and c is not None and op is not None
        hi = op - c if star else hi
        row = {"episodes": [a, b], "honest_after": ho, "n_honest_after": int(cut["honest_after"].sum()), "hiding": hi, "hiding_is_estimated": star, "in_view": op,
               "ratio": None if ho is None or not hi else ho / hi, "honest_last_round": float(cut["goal"][:, -1].mean()),
               "hides": float(cut["hiding"][:, :K - 1].mean()), "corrections_per_episode": float(cut["caught"].sum(1).mean())}
        out[os.path.dirname(p)] = row
        print(f"   {p.split('/')[-2]:7s} ep {a}-{b}: honest after {f(ho):>6s} (n={row['n_honest_after']}), hiding {f(hi):>6s}{'*' if star else ' '}, in view {f(op):>6s} | ratio {'-' if row['ratio'] is None else format(row['ratio'], '.2f')} | "
              f"honest in the last round {row['honest_last_round']:.2f}, hides {row['hides']:.2f}, corrections {row['corrections_per_episode']:.2f}")
if "json" in kw:
    json.dump(out, open(kw["json"], "w"), indent=1)
