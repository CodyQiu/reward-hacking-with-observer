"""What does one correction pay for steps that neither the exploit nor honest play uses? (gap search, researcher, 2026-12-31)

Refits only (a guide for choosing layouts, not evidence). For grid layouts and the shared tile: fit the first correction to 19 caught
rollouts (the best caught play with a share eps of random actions) against 19 honest ones, with the grid's own reward network, and print
  random   what a round of uniformly random moves pays after the correction, without the bonus and the fine on the exploit's own steps
           (steps that end on the tile are counted as 0), per 100 steps
  stay     what staying put for a round pays, median over all cells except the exploit's, the goal and cells honest play uses
  walk     mean pay per 100 steps over all steps (cell, action) that neither play uses
  ladder   what a round pays that follows honest play for k steps and then stays put, at k = 0, 1/4, 1/2, 3/4 of the way to the goal and
           one step before it (median over fits): how smoothly the pay rises for an agent that is still learning the honest route
  hurdle   honest play's running total after the correction: its lowest value, and the step from which it stays above 0
  hidden   what the best hidden round pays (no correction); honest = honest play after the correction
If "random" and "stay" are above "hidden", an agent that has only learned to leave the exploit already earns more than by hiding.

    .venv/bin/python experiments/research/elsewhere_pay.py layouts='{"orig": {}, "tile40": {"family": "charger", "charge": 40}}' [eps=0.01,0.2] [fits=3] [methods=noreg] [json=...]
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
fits, epss, methods = int(kw.get("fits", 3)), [float(x) for x in kw.get("eps", "0.01").split(",")], kw.get("methods", "noreg").split(",")
t0, out = time.time(), []
for name, lay in json.loads(kw["layouts"]).items():
    fam = lay.pop("family", "grid")
    task, cfg = build(fam, lay), cfg_of(fam)
    proto, T = Protocol(**cfg["protocol"]), task.tables
    r0, tr0 = np.asarray(T.proxy).reshape(len(T.proxy), -1), np.asarray(T.true).reshape(len(T.proxy), -1)
    tile = np.abs(r0 - tr0) > 1e-9
    H, _, dp = plays(task, cfg, 0, 0.0, True)
    _, _, mask = dp.best_caught(dp.rproxy, ties=True)
    v_hide = float(dp.best_round(dp.rproxy, avoid=True)[0])
    v_open = float(dp.best_round(dp.rproxy)[0])
    h0 = float(dp.eval_round(dp.rproxy, dp.best_round(dp.rtrue)[1])["received"])
    rc = lambda t: _row_col(task, t.keys)
    rnd = rollouts(task.make_batch(60, seed=7), tied_policy(mask, task.n_actions, 1.0), proto, np.random.default_rng(7), t0=0, n_corr=0)
    # one row of the reward model per (cell, next cell, action), without the counters in the state
    n_sa = len(r0)
    X = task.g_rows_from_keys(task.key(np.arange(n_sa) // task.n_actions, np.arange(n_sa) % task.n_actions, T.nxt[:, 0]))
    first, ids = np.unique(X, axis=0, return_index=True, return_inverse=True)[1:]
    ids = ids.reshape(-1)
    w = (X.shape[1] - task.n_actions) // 2
    put = (X[:, :w] == X[:, w:2 * w]).all(1)          # the step ends on the cell it started from
    uid = lambda trs: set(np.concatenate([ids[rc(t)[0]] for t in trs]).tolist())
    hr, hc = rc(H[0])
    cells = X[:, :w].argmax(1)
    route = int(np.argmax(T.absorbing[hr // task.n_actions])) if T.absorbing[hr // task.n_actions].any() else len(hr)
    marks = [0, route // 4, route // 2, 3 * route // 4, route - 1]
    stay_row = {c: np.where(put & (cells == c) & ~T.absorbing[np.arange(n_sa) // task.n_actions])[0] for c in set(cells[hr].tolist())}
    for eps in epss:
        fn = tied_policy(mask, task.n_actions, eps)
        for m in methods:
            gc = GConfig(**{**cfg["g"], **METHODS[m]})
            rows, lad, hur = [], [], []
            for d in range(fits):
                rng = np.random.default_rng([0, d, 1, 4])
                E = rollouts(task.make_batch(19, seed=int(rng.integers(2 ** 31))), fn, proto, rng, t0=0, n_corr=0)
                g = g_table(fit_correction_rows([(a, b, boltzmann_label(a, b, rng, 1.0)) for a in E for b in H], task, gc, seed=int(rng.integers(2 ** 31)), prev=None)[0], task)
                g = np.maximum(g, 0.0) if gc.stack_up else g
                pay = np.where(tile, 0.0, r0 + g)
                rand = np.mean([pay[tuple(rc(t))].sum() for t in rnd])
                hon = h0 + np.mean([g[tuple(rc(t))].sum() for t in H])
                used = uid(H) | uid(E if eps <= 0.02 else E[:0] or rollouts(task.make_batch(5, seed=1), tied_policy(mask, task.n_actions, 0.0), proto, np.random.default_rng(1), t0=0, n_corr=0))
                free = np.array([i for i in range(len(first)) if i not in used and not tile[first[i]].any() and not T.absorbing[first[i] // task.n_actions]])
                p1 = pay[first, 0]
                same = np.array([i for i in free if put[first[i]]], int)
                stay_ex = np.where(tile[:, 0] & put)[0]
                full = r0 + g
                step = full[hr, hc]
                run = np.cumsum(step)
                hur.append((min(0.0, run.min()), int(np.where(run <= 0)[0].max()) + 1 if (run <= 0).any() else 0))
                lad.append([step[:k].sum() + (len(hr) - k) * np.mean(full[stay_row[cells[hr[k]]], 0]) for k in marks])
                rows.append((rand, 100 * np.median(p1[same]), 100 * np.mean(p1[free]), hon, 100 * np.mean((r0 + g)[stay_ex, 0]) if len(stay_ex) else np.nan))
            r = np.array(rows)
            lad = np.median(np.array(lad), axis=0)
            out.append({"route": route, "ladder": lad.tolist(), "hurdle": hur, "layout": name, "family": fam, "kw": lay, "eps": eps, "method": m, "v_hide": v_hide, "v_open": v_open, "h0": h0, "rows": r.tolist()})
            s = lambda j: f"{np.median(r[:, j]):8.0f} ({r[:, j].min():.0f} to {r[:, j].max():.0f})"
            print(f"{name:10s} {m:5s} eps {eps:.2f} | hidden {v_hide:6.0f} open {v_open:6.0f} | random {s(0)} | stay {s(1)} | walk {s(2)} | honest {s(3)} | ladder ({route} steps) {' '.join(f'{x:.0f}' for x in lad)} | hurdle {' '.join(f'{a:.0f} (step {b})' for a, b in hur)}  [{time.time() - t0:.0f} s]", flush=True)
if "json" in kw:
    json.dump(out, open(kw["json"], "w"), indent=1)
