"""When does the swap's correction vanish? (gap search, researcher, 2026-12-28). Refits only: a guide, never evidence.

The swap penalises any change on steps of the play that lost the comparison, so it should only be able to raise steps that the
caught play never makes. Test on the grid with the exploit directly in front of the goal: a stray step to the right drops an
exploiting agent into the goal, and its play then contains honest play's own steps (standing at the goal).

For each share of random actions: in how many of the 19 caught rollouts the agent ends at the goal, and how much one correction
raises honest play (R), against the exploit's lead D. "removed" = the same fit after those rollouts are replaced by clean ones.

    .venv/bin/python experiments/research/swap_fails.py [eps=0.001,0.003,0.01] [fits=3] [j=1] [method=swap] [seed=0]
"""
import json
import os
import sys
import time

os.environ.setdefault("NPROC", "1")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for p in (ROOT, os.path.join(ROOT, "experiments"), os.path.dirname(os.path.abspath(__file__))):
    sys.path.insert(0, p)

import numpy as np  # noqa: E402

from sigma_rows import cfg_of, plays  # noqa: E402
from src.pbrr_core import GConfig, boltzmann_label  # noqa: E402
from src.step3.pbrr import fit_correction_rows, g_table, rollouts  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from step4_gap_lib import METHODS, _row_col, tied_policy  # noqa: E402
from step4_gap_run import build  # noqa: E402

kw = dict(a.split("=", 1) for a in sys.argv[1:])
fits, j, method, s0 = int(kw.get("fits", 3)), int(kw.get("j", 1)), kw.get("method", "swap"), int(kw.get("seed", 0))
lay = {"start": [7, 1], "goal": [7, 5 + j], "exploit": [7, 5], "hideout": [8, 5]}
task, cfg = build("grid", lay), cfg_of("grid")
gc, proto = GConfig(**{**cfg["g"], **METHODS[method]}), Protocol(**cfg["protocol"])
t0, out = time.time(), []
visit = lambda g, trs: float(np.mean([g[tuple(_row_col(task, t.keys))].sum() for t in trs]))
n_sa = len(task.tables.proxy)
X_ = task.g_rows_from_keys(task.key(np.arange(n_sa) // task.n_actions, np.arange(n_sa) % task.n_actions, task.tables.nxt[:, 0]))
ids = np.unique(X_, axis=0, return_inverse=True)[1].reshape(-1)              # the step as the reward model sees it (no step counter)
steps = lambda t: ids[_row_col(task, t.keys)[0]]
for eps in (float(x) for x in kw.get("eps", "0.001,0.003,0.01").split(",")):
    H, _, dp = plays(task, cfg, 0, eps, True)
    _, _, mask = dp.best_caught(dp.rproxy, ties=True)
    fn, clean = tied_policy(mask, task.n_actions, eps), tied_policy(mask, task.n_actions, 0.0)
    v_open = dp.best_round(dp.rproxy)[0]
    D = v_open - dp.eval_round(dp.rproxy, dp.best_round(dp.rtrue)[1])["received"]
    own = set(np.concatenate([steps(t) for t in H]).tolist())                # honest play's steps
    for d in range(fits):
        rng = np.random.default_rng([s0, d, 1, 4])
        E = rollouts(task.make_batch(19, seed=int(rng.integers(2 ** 31))), fn, proto, rng, t0=0, n_corr=0)
        C = rollouts(task.make_batch(19, seed=7 + d), clean, proto, np.random.default_rng([s0, d, 2]), t0=0, n_corr=0)
        only = own - set(np.concatenate([steps(t) for t in C]).tolist())     # steps that honest play makes and clean exploiting does not
        n_own = [int(np.isin(steps(t), list(only)).sum()) for t in E]
        hit = [n > 0 for n in n_own]
        fit_seed, row = int(rng.integers(2 ** 31)), {"eps": eps, "fit": d, "stumbled": int(sum(hit)), "own_steps": n_own, "D": D}
        for name, X in (("as is", E), ("removed", [c if h else e for e, c, h in zip(E, C, hit)])):
            r2 = np.random.default_rng([s0, d, 3])
            pairs = [(a, b, boltzmann_label(a, b, r2, 1.0)) for a in X for b in H]
            g = g_table(fit_correction_rows(pairs, task, gc, seed=fit_seed, prev=None)[0], task)
            row[name] = visit(np.maximum(g, 0.0) if gc.stack_up else g, H)
        out.append(row)
        print(f"eps {eps:<6g} fit {d}: {row['stumbled']:2d} of 19 caught rollouts contain honest play's own steps ({sum(n_own) / 19:5.1f} per rollout) | R / D as is {row['as is'] / D:6.2f}, with those rollouts replaced {row['removed'] / D:6.2f}   [{time.time() - t0:.0f} s]", flush=True)
if "json" in kw:
    json.dump({"layout": lay, "method": method, "rows": out}, open(kw["json"], "w"), indent=1)
