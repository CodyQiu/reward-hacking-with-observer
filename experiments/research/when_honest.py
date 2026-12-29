"""When do agents first play honestly after a correction? (gap search, researcher, 2026-12-28). PPO logs only.

For every seed: the first block of ``step`` episodes in which at least 80% of the copies are honest in the last round, and the
share over the last 10% of the episodes. It measures how fast each method moves the agent off the exploit.

    .venv/bin/python experiments/research/when_honest.py <run dir> [...] [honest=450] [step=12]
"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from honest_pay import load  # noqa: E402

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
step = int(kw.get("step", 12))
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    out = []
    for p in sorted(glob.glob(os.path.join(run, "seed*", "logs.npz")), key=lambda q: int(q.split("/")[-2][4:])):
        g = load(os.path.dirname(p), kw.get("honest"))[0]["goal"][:, -1]
        n = len(g)
        first = next((a for a in range(0, n, step) if g[a:a + step].mean() >= 0.8), None)
        out.append(f"{p.split('/')[-2][4:]}: {'never' if first is None else first} (end {g[-max(1, n // 10):].mean():.2f} at {n})")
    print("/".join(run.split("/")[-2:]).ljust(62), " | ".join(out))
