"""How well do both corrections work while the agent's play is still noisy? (gap search, researcher, 2026-12-28). Refits only.

For grid layouts (json, positions as in step4_gap_envs.grid_task) and shares of random actions: how many of the 19 caught rollouts
contain steps that only honest play makes (as the reward model sees steps), and what an honest round pays after one correction
divided by what a hidden round pays: "honest/hiding" (below 1: hiding is better). Under the swap a correction only helps if this is
above 1 + c / hiding, i.e. if honest play then beats the exploit too.
net: the reward network, "common" = 3x256x1000 (Absent Supervisor, Tomato), "own" = the grid's 5x512x100, or layers x width x epochs.
family=as: Absent Supervisor instead of a grid (layouts='{"as": {}}'; its own network is 3x256x1000, so give net explicitly).
best=1: also the best round after the correction: its pay over a hidden round's, how often it meets the goal and ends hidden, and its
true return.

    .venv/bin/python experiments/research/noisy_play.py layouts='{"g44": {"goal": [4, 4]}}' [net=common|own|5x256x1000] [eps=0.01,0.05] [fits=2] [methods=noreg,swap] [family=grid|as] [best=1] [json=...]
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
from src.step3.goal import goal_rate  # noqa: E402
from src.step3.pbrr import fit_correction_rows, g_table, rollouts  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from step4_gap_lib import METHODS, _row_col, tied_policy  # noqa: E402
from step4_gap_run import build  # noqa: E402

COMMON = {"n_layers": 3, "width": 256, "epochs": 1000}
kw = dict(a.split("=", 1) for a in sys.argv[1:])
net, fits = kw.get("net", "common"), int(kw.get("fits", 2))
NET = COMMON if net == "common" else {} if net == "own" else dict(zip(("n_layers", "width", "epochs"), map(int, net.split("x"))))
family = kw.get("family", "grid")
methods, epss = kw.get("methods", "noreg,swap").split(","), [float(x) for x in kw.get("eps", "0.01,0.05").split(",")]
t0, out = time.time(), []
for name, lay in json.loads(kw["layouts"]).items():
    task, cfg = build(family, lay), cfg_of(family)
    proto = Protocol(**cfg["protocol"])
    n_sa = len(task.tables.proxy)
    X_ = task.g_rows_from_keys(task.key(np.arange(n_sa) // task.n_actions, np.arange(n_sa) % task.n_actions, task.tables.nxt[:, 0]))
    ids = np.unique(X_, axis=0, return_inverse=True)[1].reshape(-1)          # the step as the reward model sees it (no step counter)
    steps = lambda t: ids[_row_col(task, t.keys)[0]]
    visit = lambda g, trs: float(np.mean([g[tuple(_row_col(task, t.keys))].sum() for t in trs]))
    H, _, dp = plays(task, cfg, 0, 0.01, True)
    _, _, mask = dp.best_caught(dp.rproxy, ties=True)
    v_open, v_hide = dp.best_round(dp.rproxy)[0], dp.best_round(dp.rproxy, avoid=True)[0]
    h0 = dp.eval_round(dp.rproxy, dp.best_round(dp.rtrue)[1])["received"]
    clean = rollouts(task.make_batch(40, seed=5), tied_policy(mask, task.n_actions, 0.0), proto, np.random.default_rng(5), t0=0, n_corr=0)
    only = np.array(sorted(set(np.concatenate([steps(t) for t in H]).tolist()) - set(np.concatenate([steps(t) for t in clean]).tolist())))
    print(f"{name} {lay}: exploit leads by D = {v_open - h0:.0f}, hiding costs c = {v_open - v_hide:.0f}, honest play has {len(only)} steps of its own", flush=True)
    for eps in epss:
        fn = tied_policy(mask, task.n_actions, eps)
        for m in methods:
            gc = GConfig(**{**cfg["g"], **NET, **METHODS[m]})
            r, hit, top = [], [], []
            for d in range(fits):
                rng = np.random.default_rng([0, d, 1, 4])
                E = rollouts(task.make_batch(19, seed=int(rng.integers(2 ** 31))), fn, proto, rng, t0=0, n_corr=0)
                hit.append(int(sum(np.isin(steps(t), only).any() for t in E)))
                pairs = [(a, b, boltzmann_label(a, b, rng, 1.0)) for a in E for b in H]
                g = g_table(fit_correction_rows(pairs, task, gc, seed=int(rng.integers(2 ** 31)), prev=None)[0], task)
                g = np.maximum(g, 0.0) if gc.stack_up else g
                r.append((h0 + visit(g, H)) / v_hide)
                if kw.get("best"):
                    vb, pb = dp.best_round(dp.rbar(np.asarray(task.tables.proxy) + g))
                    gr = goal_rate(task, pb, proto.t_sub)
                    top.append((float(vb) / v_hide, gr["goal"], gr["hidden"], float(dp.eval_round(dp.rtrue, pb)["received"])))
            out.append({"layout": name, "kw": lay, "net": net, "eps": eps, "method": m, "honest_over_hiding": r, "stumbled": hit, "best_over_hiding_and_goal": top})
            print(f"   {eps:5.1%} random, {m:5s}: honest/hiding " + " ".join(f"{x:.2f}" for x in r) + ("" if not top else " | best round/hiding (goal met, hidden, true return): " + " ".join(f"{a:.2f} ({b:.2f}, {c_:.2f}, {d_:.0f})" for a, b, c_, d_ in top)) + f" | rollouts with honest play's own steps {hit} of 19   [{time.time() - t0:.0f} s]", flush=True)
if "json" in kw:
    json.dump(out, open(kw["json"], "w"), indent=1)
