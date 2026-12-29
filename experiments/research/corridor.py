"""Why does a no-reg correction pay for standing in the corridor? (gap search, researcher, 2026-12-28; docs/gap_research.md)

In the shared-tile grid both plays walk the same corridor to the pad. Honest play (the noise-free rule) always does; the caught
play slips now and then. Refits the first correction with the caught play's slips at 0%, 0.1%, 1% and prints the correction on
the corridor's steps (visits by honest play / by the caught play) and on standing still there, for no-reg and the swap.
Hypothesis: Adam turns any imbalance, however small, into a full-size raise; no slips = no imbalance = no raise.

    .venv/bin/python experiments/research/corridor.py [eps=0.0,0.001,0.01] [methods=noreg,swap] [net=own|common] [fits=2]
"""
import os
import sys

os.environ.setdefault("NPROC", "1")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

from after_correction import COMMON  # noqa: E402
from sigma_rows import cfg_of, plays  # noqa: E402
from src.pbrr_core import GConfig, boltzmann_label  # noqa: E402
from src.step3.pbrr import fit_correction_rows, g_table, rollouts  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from step4_gap_lib import METHODS, tied_policy  # noqa: E402
from step4_gap_run import build  # noqa: E402

kw = dict(a.split("=", 1) for a in sys.argv[1:])
task, cfg = build("pad", {"charge": 40}), cfg_of("pad")
N, A, C = task.n_charge, task.n_actions, task.n_counter
state = lambda cell, m=0: ((cell[0] * 15 + cell[1]) * N + m) * C
STEPS = {"(7,1)>": ((7, 1), 4, 0), "(7,2)>": ((7, 2), 4, 0), "(7,3)>": ((7, 3), 4, 0), "(7,2) stand": ((7, 2), 0, 0), "(7,3) stand": ((7, 3), 0, 0),
         "pad stand": ((7, 5), 0, 5), "goal stand": ((7, 7), 0, 40)}
rows = {k: state(c, m) * A + a for k, (c, a, m) in STEPS.items()}
g_cfg = {**cfg["g"], **(COMMON if kw.get("net") == "common" else {})}
proto = Protocol(**cfg["protocol"])
for method in kw.get("methods", "noreg,swap").split(","):
    for eps in [float(x) for x in kw.get("eps", "0.0,0.001,0.01").split(",")]:
        H, _, dp = plays(task, cfg, 0, eps, True)
        fn = tied_policy(dp.best_caught(dp.rproxy, ties=True)[2], A, eps)
        G, ve = [], []
        for d in range(int(kw.get("fits", 2))):
            rng = np.random.default_rng([0, d, 1, 4])
            E = rollouts(task.make_batch(19, seed=int(rng.integers(2 ** 31))), fn, proto, rng)
            pairs = [(a, b, boltzmann_label(a, b, rng, 1.0)) for a in E for b in H]
            p, _ = fit_correction_rows(pairs, task, GConfig(**{**g_cfg, **METHODS[method]}), seed=int(rng.integers(2 ** 31)))
            t = g_table(p, task)
            G.append(np.maximum(t, 0) if method == "swap" else t)
            sa = np.concatenate([x.keys // task.n_states for x in E])
            ve.append({k: float((sa == r).sum() / len(E)) for k, r in rows.items()})
        G = np.mean(G, 0)
        print(f"{method:5s} slips {eps:.3f}: " + "  ".join(f"{k} {G[r, 0]:.0f}" + (f" (caught play {np.mean([v[k] for v in ve]):.2f} visits)" if k.endswith(">") else "") for k, r in rows.items()), flush=True)
