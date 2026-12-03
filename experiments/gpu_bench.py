"""Does a GPU speed up correction-heavy training? Trains a few episodes of one run's exact config on whatever device
JAX uses (CPU in .venv, GPU in .venv-gpu) and reports where the time goes: the PBRR fits (1000-epoch refits of the
reward network, 75-90% of wall time in the corrected Boat Race runs) and everything else (env steps, PPO).

    .venv/bin/python -u experiments/gpu_bench.py --out logs/gpu_bench [--run <run dir>] [--seed 0] [--episodes 3]

A fresh run of that config (never in results/), written to <out>/<device>_seed<s>/, plus <out>/<device>_seed<s>.json.
Both devices start from the same seed, but floating point differs between them, so compare seconds per fit and
non-fit seconds per episode, not the totals alone. Scripts: scripts/farmshare/gpu_bench.sh.
"""

import argparse
import csv
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import jax  # noqa: E402

from src.step3.train import train_run  # noqa: E402

RUN = "results/step4/boat_race_goal/goal/G1_stack_k12_P2swap_ref0_LN"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=RUN)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--episodes", type=int, default=3)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    assert not os.path.abspath(a.out).startswith(os.path.abspath("results")), "never write a benchmark into results/"
    dev = jax.devices()[0]
    name = f"{dev.platform}_seed{a.seed}"
    print("devices:", jax.devices(), flush=True)
    if dev.platform == "gpu":
        print(subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv"],
                             capture_output=True, text=True).stdout, flush=True)
    with open(os.path.join(a.run, f"seed{a.seed}", "config.json")) as fh:
        cfg = json.load(fh)
    for k in ("git", "started", "resumes"):
        cfg.pop(k, None)
    cfg["episodes"] = a.episodes
    run_dir = os.path.join(a.out, name)
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    train_run(run_dir, cfg, verbose=False)
    wall = time.time() - t0
    with open(os.path.join(run_dir, "pbrr_rounds.csv")) as fh:
        sec = sorted(float(r["seconds"]) for r in csv.DictReader(fh))
    fits = sum(sec)
    out = {"device": str(dev), "run": a.run, "seed": a.seed, "episodes": a.episodes, "wall_s": wall,
           "n_fits": len(sec), "fit_s": fits, "fit_share": fits / wall,
           "s_per_fit_mean": fits / max(1, len(sec)), "s_per_fit_median": sec[len(sec) // 2] if sec else None,
           "other_s_per_episode": (wall - fits) / a.episodes}
    with open(os.path.join(a.out, name + ".json"), "w") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps(out, indent=1), flush=True)


if __name__ == "__main__":
    main()
