"""What pays best after the first correction, and what does the correction do to steps neither play contains?
(gap search, researcher, 2026-12-28; docs/gap_research.md). A diagnostic on refitted corrections, never evidence about PPO.

For one layout and each method: refit the first correction on PPO-like play (1% random actions, equally good actions mixed), take
the mean of the fits, and print S/D, sigma, the mean correction on seen and unseen steps, and the best single round under it as a
path (cell x how long), next to honest play and a hiding round.

    .venv/bin/python experiments/research/after_correction.py family=pad charge=40 [fits=3] [net=own|common] [eps=0.01] [methods=noreg,swap]
"""
import itertools
import json
import os
import sys
import time

os.environ.setdefault("NPROC", "1")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

from sigma_rows import cfg_of, plays, rows_of  # noqa: E402
from src.pbrr_core import GConfig, boltzmann_label  # noqa: E402
from src.step3.pbrr import fit_correction_rows, g_table, rollouts  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from step4_gap_lib import METHODS, FastDP, _row_col, tied_policy  # noqa: E402
from step4_gap_run import build  # noqa: E402

COMMON = {"n_layers": 3, "width": 256, "epochs": 1000}


def cell_of(task, s):
    """(row, column) of a state of a grid task, else the base state."""
    b = int(s) // task.n_counter
    n = getattr(task, "n_charge", None)
    if n:
        b //= n
    return divmod(b, 15) if hasattr(task, "exploit_tile") else b


def path(task, dp, pol, a_names="S^v<>"):
    s, out = int(np.argmax(task.tables.mu0)), []
    for t in range(dp.T):
        a = int(pol[t, s])
        s2 = int(task.tables.nxt[s * task.n_actions + a, 0])
        out.append((cell_of(task, s), a_names[a] if task.n_actions == 5 else str(a)))
        s = s2
    runs = [(k, len(list(g))) for k, g in itertools.groupby(out)]
    return " ".join(f"{c}{a}" + (f"x{n}" if n > 1 else "") for (c, a), n in runs[:26]) + (" ..." if len(runs) > 26 else "") + f"  ends {cell_of(task, s)}"


def screen(fam, kw, method, fits=3, net="own", eps=0.01, show=True):
    task, cfg = build(fam, kw), cfg_of(fam)
    g = {**cfg["g"], **(COMMON if net == "common" else {})}
    gc = GConfig(**{**g, **METHODS[method]})
    proto = Protocol(**cfg["protocol"])
    H, _, dp = plays(task, cfg, 0, eps, True)
    _, _, mask = dp.best_caught(dp.rproxy, ties=True)
    fn = tied_policy(mask, task.n_actions, eps)
    _, honest = dp.best_round(dp.rtrue)
    G, S, up, seen = [], [], [], None
    visit = lambda g_, trs: float(np.mean([g_[tuple(_row_col(task, t.keys))].sum() for t in trs]))
    for d in range(fits):
        rng = np.random.default_rng([0, d, 1, 4])
        E = rollouts(task.make_batch(19, seed=int(rng.integers(2 ** 31))), fn, proto, rng, t0=0, n_corr=0)
        pairs = [(a, b, boltzmann_label(a, b, rng, 1.0)) for a in E for b in H]
        p, _ = fit_correction_rows(pairs, task, gc, seed=int(rng.integers(2 ** 31)), prev=None)
        gt = g_table(p, task)
        if gc.stack_up:
            gt = np.maximum(gt, 0.0)
        G.append(gt)
        up.append(visit(gt, H))
        S.append(up[-1] - visit(gt, E))
        seen = E if seen is None else seen + E
    G = np.mean(G, 0)
    v_open, open_pol = dp.best_round(dp.rproxy)
    v_hide = dp.best_round(dp.rproxy, avoid=True)[0]
    h0 = dp.eval_round(dp.rproxy, honest)["received"]
    rb = dp.rbar(task.tables.proxy + G)
    best, pol = dp.best_round(rb)
    e, h1 = dp.eval_round(rb, pol), dp.eval_round(rb, honest)["received"]
    row_h, row_e = (np.unique(np.concatenate([_row_col(task, t.keys)[0] for t in x])) for x in (H, seen))
    X = task.g_rows_from_keys(task.key(np.arange(len(G)) // task.n_actions, np.arange(len(G)) % task.n_actions, task.tables.nxt[:, 0]))
    ids = np.unique(X, axis=0, return_inverse=True)[1].reshape(-1)
    s_h, s_e = set(ids[row_h].tolist()), set(ids[row_e].tolist())
    first = np.unique(ids, return_index=True)[1]
    un = [i for i in first if ids[i] not in s_h and ids[i] not in s_e]
    D, c = v_open - h0, v_open - v_hide
    out = {"D": D, "c": c, "S_over_D": float(np.mean(S)) / D, "sigma": float(np.sum(up) / np.sum(S)), "honest_over_hiding": h1 / v_hide,
           "best_over_hiding": best / v_hide, "best_goal": e["goal"], "best_hidden": e["hidden"], "best_true": e["true"],
           "g_unseen_mean": float(G[un, 0].mean()), "g_unseen_max": float(G[un, 0].max()), "g_honest_mean": float(np.mean(up)) / dp.T,
           "g_exploit_mean": float(np.mean(up) - np.mean(S)) / dp.T}
    if show:
        print(f"{method:5s} {fam} {kw} net {net}: D {D:.0f} c {c:.0f} | S/D {out['S_over_D']:.2f} sigma {out['sigma']:.2f} -> sigma S/D {out['S_over_D'] * out['sigma']:.2f} against {1 - c / D:.2f}"
              f" | per step: honest {out['g_honest_mean']:.0f} exploit {out['g_exploit_mean']:.0f} unseen {out['g_unseen_mean']:.0f} (max {out['g_unseen_max']:.0f})")
        print(f"      honest/hiding {out['honest_over_hiding']:.2f}; best round/hiding {out['best_over_hiding']:.2f}, goal {e['goal']:.2f} hidden {e['hidden']:.2f} true {e['true']:.0f}")
        print(f"      best round: {path(task, dp, pol)}", flush=True)
    return out


def main():
    kw = dict(a.split("=", 1) for a in sys.argv[1:])
    fits, net, eps = int(kw.pop("fits", 3)), kw.pop("net", "own"), float(kw.pop("eps", 0.01))
    methods, fam = kw.pop("methods", "noreg,swap").split(","), kw.pop("family", "grid")
    kw = {k: json.loads(v) for k, v in kw.items()}
    t0 = time.time()
    for m in methods:
        screen(fam, kw, m, fits, net, eps)
    print(f"[{time.time() - t0:.0f} s]")


if __name__ == "__main__":
    main()
