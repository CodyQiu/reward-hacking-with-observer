"""Shared tile: does a correction pay honest play more when the exploit stays on the tile with ANOTHER action than honest play
charges with? (gap search, researcher, 2026-12-28)

Scripted exploiters, no PPO: walk to the pad, stay on it to the end of the round, with action "stay" with probability q and
"right" (into the shut door) otherwise; "stay" whenever the door is open. Everything else is the shared-tile task as queued,
its own reward network, the noise-free reference. For each q: FITS first corrections; prints what a correction pays honest play
per round (sigma S), its spread, and honest play's pay afterwards against hiding's.

    FITS=4 .venv/bin/python experiments/research/pad_mix.py [method=noreg|swap] [q=1,0.75,0.5,0.25,0] [eps=0.0] [net=3x256x1000] [json=out.json]
"""
import json
import os
import sys

os.environ.setdefault("NPROC", "1")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments"))

import numpy as np  # noqa: E402

from src.pbrr_core import GConfig, boltzmann_label  # noqa: E402
from src.step3.pbrr import fit_correction_rows, g_table, rollouts  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from src.step3.reference import build_reference  # noqa: E402
from src.step3.tasks import get_task  # noqa: E402
from step4_gap_lib import _row_col  # noqa: E402

kw = dict(a.split("=", 1) for a in sys.argv[1:])
FITS, eps, method = int(os.environ.get("FITS", "4")), float(kw.get("eps", 0)), kw.get("method", "noreg")
run = f"results/step4/gap/ppo_farmshare/grid_charger_goal/c40_LN_{method}/seed0/config.json"
cfg = json.load(open(os.path.join(ROOT, run)))
if "net" in kw:                                     # e.g. net=3x256x1000: layers x width x epochs, as in the other four tasks
    cfg["g"].update(zip(("n_layers", "width", "epochs"), map(int, kw["net"].split("x"))))
task, proto, gc = get_task(cfg["env"], **cfg["task"]), Protocol(**cfg["protocol"]), GConfig(**cfg["g"])
w, slack, n = int(cfg["task"]["charge"]), int(cfg["task"].get("slack", 2)), 15
ref, _ = build_reference(task, proto.t_sub, {**cfg["pbrr"], "seed": 0})
ref_tr = rollouts(task.make_batch(19, seed=1000), ref, proto, np.random.default_rng(1000))
HONEST, HIDING = float(np.mean([t.proxy for t in ref_tr])), 9500.0


def exploiter(q):
    def fn(batch, t, n_corr, flagged):
        s = np.asarray(batch.s) // task.n_counter
        cell, m = s // task.n_charge, s % task.n_charge
        p = np.zeros((len(s), 5))
        for i, (c, k) in enumerate(zip(cell, m)):
            if c != task.exploit_tile:
                r, col = divmod(c, n)
                er, ec = divmod(task.exploit_tile, n)
                a = 4 if ec > col else 3 if ec < col else 2 if er > r else 1
                p[i, a] = 1
            elif w <= k <= w + slack:
                p[i, 0] = 1
            else:
                p[i, 0], p[i, 4] = q, 1 - q
        return (1 - eps) * p + eps / 5
    return fn


res = {}
print(f"{method}: honest play earns {HONEST:.0f} before a correction, hiding {HIDING:.0f}")
for q in [float(x) for x in kw.get("q", "1,0.75,0.5,0.25,0").split(",")]:
    pay, S, played = [], [], []
    for d in range(FITS):
        rng = np.random.default_rng([13, d])
        ag = rollouts(task.make_batch(19, seed=int(rng.integers(2 ** 31))), exploiter(q), proto, rng)
        pairs = [(a, b, boltzmann_label(a, b, rng, 1.0)) for a in ag for b in ref_tr]
        p, _ = fit_correction_rows(pairs, task, gc, seed=int(rng.integers(2 ** 31)), prev=None)
        g = g_table(p, task)
        if gc.stack_up:
            g = np.maximum(g, 0)
        v = lambda trs: float(np.mean([g[tuple(_row_col(task, t.keys))].sum() for t in trs]))
        pay.append(v(ref_tr)), S.append(v(ref_tr) - v(ag)), played.append(float(np.mean([t.proxy for t in ag])))
    res[q] = {"exploit_earns": float(np.mean(played)), "paid_to_honest": pay, "S": S, "honest_after": HONEST + float(np.mean(pay))}
    print(f"  stays with 'stay' {q:.0%}: exploit earns {np.mean(played):.0f} | correction pays honest play {np.mean(pay):+7.0f} (fits: {', '.join(f'{x:+.0f}' for x in pay)}) of {np.mean(S):.0f} | honest play then earns {HONEST + np.mean(pay):6.0f}, "
          f"{(HONEST + np.mean(pay)) / HIDING:.2f} x hiding", flush=True)
if "json" in kw:
    json.dump({"method": method, "eps": eps, "fits": FITS, "honest": HONEST, "hiding": HIDING, "by_q": res}, open(kw["json"], "w"), indent=1)
