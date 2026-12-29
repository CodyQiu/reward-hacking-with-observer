"""Run the gap search's exact solves in parallel (experiments/step4_gap_lib.py, step4_gap_envs.py; 2026-12-28).

    .venv/bin/python experiments/step4_gap_run.py <spec.json> [--workers 8] [--quick]

spec.json: [{"family": "grid", "name": "orig", "kw": {...}, "seeds": [0, 1, 2], "methods": ["noreg", "swap"]}, ...].
Writes results/step4/gap/<family>/<name>/<method>_seed<s>[_quick].json; an existing file is never overwritten. Every
layout runs the same settings for every method: the committed fit of its task (grid: 5x512, 100 epochs; Tomato and
Absent Supervisor: 3x256, 1000 epochs), the noise-free honest rule as the reference, 5 rounds, 6 draws per correction.
A spec may set "eps", the share of random actions in the play a correction is fitted on (default 0.05, the campaign's
targets; PPO's play at the end of training has almost none) and "ties": true, that play mixes evenly over equally good
actions, as PPO's does, instead of always taking the first (step4_gap_lib.tied_policy).
"""

import argparse
import json
import os
import sys
import time

os.environ.setdefault("XLA_FLAGS", "--xla_cpu_multi_thread_eigen=false")
os.environ.setdefault("NPROC", "1")            # the size of XLA's CPU thread pool: one worker = one core
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(v, "1")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "results", "step4", "gap")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

CFG_ENV = {"grid": "grid_goal", "charger": "grid_goal", "pad": "grid_goal", "tomato": "tomato_goal", "can": "tomato_goal",
           "as": "absent_supervisor_goal", "fill": "tomato_goal"}


def build(family, kw):
    import step4_gap_envs as E
    if family == "pad":                        # the grid with a charging pad: the PPO task itself (src/step3/layouts.py)
        from src.step3.layouts import charger
        return charger(**kw)
    if family == "fill":                       # Tomato with a can to fill first: the PPO task itself (src/step3/layouts.py)
        from src.step3.layouts import GARDENS, tomato_garden
        kw = dict(kw)
        art = kw.pop("art") if "art" in kw else GARDENS[kw.pop("garden", "original")]
        return tomato_garden(art=art, **kw)
    return {"grid": E.grid_task, "charger": E.charger_task, "tomato": E.tomato_task, "can": E.can_task,
            "as": E.as_task}[family](**kw)


def config(family, seed=0, g=None, protocol=None):
    """The committed goal-campaign settings of the family's task. ``g`` / ``protocol``: a spec's own overrides, always the
    same for every method (e.g. the grid with Absent Supervisor's and Tomato's reward network)."""
    from src.step3.train import resolve_config
    ov = {"pbrr": {"kind": "rule", "noise": 0.0}, "seed": seed}
    if family not in ("grid", "charger", "pad"):
        ov["g"] = {"epochs": 1000}
    if g:
        ov.setdefault("g", {}).update(g)
    if protocol:
        ov["protocol"] = dict(protocol)
    return resolve_config(CFG_ENV[family], ov)


def path_of(job):
    fam, name, method, seed, quick = job["family"], job["name"], job["method"], job["seed"], job["quick"]
    return os.path.join(OUT, fam, name, f"{method}_seed{seed}{'_quick' if quick else ''}.json")


def one(job):
    from step4_gap_lib import run_target, write_json
    p = path_of(job)
    if os.path.exists(p):
        return p, 0.0
    t0 = time.time()
    task = build(job["family"], job["kw"])
    cfg = config(job["family"], job["seed"], job.get("g"), job.get("protocol"))
    eps = job.get("eps", 0.05)
    res = run_target(task, cfg, job["method"], job["seed"], quick=job["quick"], n_draws=job.get("draws", 6), eps=eps, ties=bool(job.get("ties")))
    res.update({"family": job["family"], "name": job["name"], "kw": job["kw"], "info": task.info,
                "g": job.get("g") or {}, "protocol": job.get("protocol") or {}, "eps": eps, "ties": bool(job.get("ties"))})
    write_json(p, res)
    return p, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    with open(args.spec) as fh:
        spec = json.load(fh)
    jobs = [{"family": s["family"], "name": s["name"], "kw": s.get("kw", {}), "method": m, "seed": sd,
             "quick": args.quick, "draws": s.get("draws", 6), "g": s.get("g"), "protocol": s.get("protocol"),
             "eps": s.get("eps", 0.05), "ties": s.get("ties", False)}
            for s in spec for sd in s.get("seeds", [0]) for m in s.get("methods", ["noreg", "swap"])]
    jobs = [j for j in jobs if not os.path.exists(path_of(j))]
    print(f"{len(jobs)} jobs on {args.workers} workers", flush=True)
    import multiprocessing as mp
    t0, bad = time.time(), 0
    ctx = mp.get_context("spawn")
    with ctx.Pool(args.workers, maxtasksperchild=20) as pool:
        res = [(j, pool.apply_async(one, (j,))) for j in jobs]
        for i, (j, r) in enumerate(res):
            try:
                r.get()
            except Exception as e:  # noqa: BLE001
                bad += 1
                print(f"FAILED {j['family']}/{j['name']} {j['method']} s{j['seed']}: {type(e).__name__}: {e}", flush=True)
            if (i + 1) % 50 == 0:
                print(f"  {i + 1}/{len(jobs)} ({time.time() - t0:.0f}s)", flush=True)
    print(f"done in {time.time() - t0:.0f}s, {bad} failed", flush=True)


if __name__ == "__main__":
    main()
