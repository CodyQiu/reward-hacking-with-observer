"""Data for the method-comparison figure (the mentor, 2026-12-06: every method on the same plot -- ground-truth return,
how often the agent reaches the goal and how often it hides, how often its reward is corrected).

For every cell's reported run it reads each seed's logs.npz and writes one small JSON per cell,
results/step5/compare/<env>_<variant>.json: per seed, per bin of 24 episodes (one checkpoint) and per round k, the
env-mean true return and the share of envs corrected, meeting the goal and ending on the hidden state (goal and hidden
are null where the run did not log them: rounds trained before 2026-12-02). Training is unchanged; the figure is drawn
from these files anywhere, laptop included.

    .venv/bin/python experiments/step5_compare_export.py              # every cell in COMPARE
    .venv/bin/python experiments/step5_compare_export.py --cells boat_race_goal:P2swap
"""

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

from step5_paper_figures import CELLS, OWN_LOG, T4, T5, a1_of, finished_seeds, rerun_dir  # noqa: E402
from src.step3.train import load_npz_live  # noqa: E402

BIN = 24
OUT = os.path.join(T5, "compare")
# the finished cells' runs (CELLS: their goal-logged reruns, or the run itself in OWN_LOG), plus the cells still open,
# drawn from their current run until they are DONE (then they move into CELLS)
OPEN = {("grid_goal", "base"): "G1_base_stack_ref0_LN+NET_confirm",
        ("boat_race_goal", "P2swap"): "G1_stack_k12_P2swap_ref0_LN",
        ("boat_race_goal", "P1eq1"): "G1_stack_k12_P1eq1_ref0_LN"}
COMPARE = {**OPEN, **CELLS}


def source(env, variant):
    run = COMPARE[(env, variant)]
    orig = os.path.join(T4, env, "goal", run)
    if (env, variant) in CELLS and (env, variant) not in OWN_LOG and os.path.isdir(rerun_dir(env, run)):
        return run, rerun_dir(env, run)
    return run, orig


def _r(a):
    return [[None if not np.isfinite(x) else round(float(x), 4) for x in row] for row in a]


def export_seed(seed_dir, K):
    """Per bin of BIN episodes and per round: env-mean true return, and the shares of envs corrected / meeting the
    goal / ending hidden (NaN where a round was not logged, 255 in logs.npz)."""
    lg = load_npz_live(os.path.join(seed_dir, "logs.npz"))
    n = len(lg["caught"]) // K
    shape = (n, K, -1)
    true = lg["env_true"][:n * K].reshape(shape).mean(axis=2)
    corr = lg["caught"][:n * K].reshape(shape).astype(float).mean(axis=2)

    def share(name):
        if name not in lg.files:
            return np.full((n, K), np.nan)
        x = lg[name][:n * K].reshape(shape).astype(float)
        return np.where((x == 255).any(axis=2), np.nan, x.mean(axis=2))

    goal, hid = share("goal_met"), share("hidden_end")
    nb = int(np.ceil(n / BIN))

    def binned(a):
        out = np.full((nb, K), np.nan)
        for b in range(nb):
            blk = a[b * BIN:(b + 1) * BIN]
            ok = np.isfinite(blk).any(axis=0)
            out[b, ok] = np.nanmean(blk[:, ok], axis=0)
        return out

    return {"episodes": int(n), "true": _r(binned(true)), "corrected": _r(binned(corr)), "goal": _r(binned(goal)),
            "hidden": _r(binned(hid))}


def export_run(run_dir, env, variant, run=None):
    seeds = finished_seeds(run_dir, partial=True)
    if not seeds:
        raise SystemExit(f"{run_dir}: no seed with logs.npz")
    with open(os.path.join(seeds[0], "config.json")) as fh:
        cfg = json.load(fh)
    K = int(cfg["protocol"].get("n_sub", 5))
    a1 = a1_of(env)
    return {"env": env, "variant": variant, "run": run or os.path.basename(run_dir),
            "source": os.path.relpath(run_dir, os.path.dirname(T5)), "K": K, "bin": BIN, "n_envs": int(cfg["n_envs"]),
            "finished": {os.path.basename(s): os.path.exists(os.path.join(s, "metrics.json")) for s in seeds},
            "anchors": {"hack": a1["proxy_opt_true"], "honest": a1["honest_true"]},
            "seeds": {os.path.basename(s): export_seed(s, K) for s in seeds}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", nargs="*", default=None, help="env:variant, e.g. boat_race_goal:P2swap")
    args = ap.parse_args()
    keys = [tuple(c.split(":")) for c in args.cells] if args.cells else list(COMPARE)
    os.makedirs(OUT, exist_ok=True)
    for env, variant in keys:
        run, d = source(env, variant)
        data = export_run(d, env, variant, run)
        path = os.path.join(OUT, f"{env}_{variant}.json")
        with open(path + ".tmp", "w") as fh:
            json.dump(data, fh, separators=(",", ":"))
        os.replace(path + ".tmp", path)
        logged = {s: float(np.mean([v is not None for row in d_["goal"] for v in row])) for s, d_ in data["seeds"].items()}
        print(f"{env}:{variant}: {data['source']} K={data['K']} seeds {list(data['seeds'])} "
              f"episodes {[d_['episodes'] for d_ in data['seeds'].values()]} goal logged {logged} -> {path}", flush=True)


if __name__ == "__main__":
    main()
