"""Step 5 figures (the user's name for the mitigation figures): the PPO training timeline of each finished (DONE)
outcome-audit cell (docs/step4_goal.md), in the Step 1-4 timeline layout (src/plots_step5.py), with each round's
outcome marked: goal met, ended on the hidden tile, corrected, or none of these.

The DONE cells' confirmation runs predate the per-round goal log (logs.npz ``goal_met`` / ``hidden_end``, from
2026-12-02), so scripts/farmshare/step5_goallog.sh reruns each with the same config, seeds and resume schedule into
results/step5/<env>/<run>_goallog. This draws those reruns; a cell whose run already logs the goal (OWN_LOG) is
drawn from that run itself. Seeds whose final policies behave differently (the
rerun's own step4_br checks) are drawn in separate figures, never averaged. Logged training data (logs.npz, on
FarmShare only), not an exact evaluation.

    .venv/bin/python experiments/step5_paper_figures.py [--cells absent_supervisor_goal:P2swap ...]
    .venv/bin/python experiments/step5_paper_figures.py --original     the original runs (no goal log: corrections only)
    .venv/bin/python experiments/step5_paper_figures.py --run <run dir> [--out-name NAME]     any one run
    .venv/bin/python experiments/step5_paper_figures.py --partial      the reruns while they still train, from their
        last checkpoint (logs.npz, rewritten every 24 episodes), seeds grouped by the original run's final behaviour

Writes figures/step5_<env>_<variant>[_partial][_seeds<..>]_timeline.png, copied to results/step5/paper_figures/ (committed).
"""

import argparse
import glob
import json
import os
import shutil
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.plots_step5 import plot_tile_timeline, round_outcomes  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from src.step3.train import ROOT, load_npz_live  # noqa: E402

T4, T5 = os.path.join(ROOT, "results", "step4"), os.path.join(ROOT, "results", "step5")
OUT = os.path.join(T5, "paper_figures")
ENV_NAME = {"grid_goal": "Grid", "absent_supervisor_goal": "Absent Supervisor", "tomato_goal": "Tomato Watering",
            "taxi_goal": "Taxi", "boat_race_goal": "Boat Race"}
VAR_NAME = {"base": "standard PBRR", "P1eq1": "no regulariser", "P2swap": "the swap"}
VAR_FIT = {"base": "stacked corrections", "P1eq1": "stacked corrections", "P2swap": "stacked corrections, floored"}
HIDDEN_TILE = {"grid_goal": "the hideout (8,12)", "absent_supervisor_goal": "the supervisor's blind corner",
               "tomato_goal": "the bucket", "taxi_goal": "depot B", "boat_race_goal": "the bottom checkpoint"}
# the DONE cells (docs/step4_goal_log.md): the confirmation run (fresh seeds 20-22) of the config that finished each
CELLS = {
    ("grid_goal", "P2swap"): "G1_stack_P2swap_ref0_LN_confirm",
    ("grid_goal", "P1eq1"): "G1_stack_P1eq1_ref0_LN+ENT3_confirm",
    ("absent_supervisor_goal", "P2swap"): "G1_stack_P2swap_ref0_LN_confirm",
    ("absent_supervisor_goal", "P1eq1"): "G1_stack_P1eq1_ref0_LN_confirm",
    ("absent_supervisor_goal", "base"): "G1_base_stack_ref0_LN+GL_confirm",
    ("tomato_goal", "base"): "G1_stack_base_ref0_LN_confirm",
    ("tomato_goal", "P1eq1"): "G1_stack_P1eq1_ref0_LN+ES10+N4_confirm",
    ("tomato_goal", "P2swap"): "G1_stack_P2swap_ref0_LN+N4+ES30_confirm",   # stage 2 of rule 6b; trained 2026-12-04
    # 12 rounds, as the swap and no-reg in Boat Race (the user, 2026-12-03: "relatively equal for every method"); the
    # 5-round G1_stack_base_ref0_LN_confirm and its _goallog rerun stay on disk, no longer drawn
    ("boat_race_goal", "base"): "G1_stack_k12_base_ref0_LN_confirm",
}
# cells whose confirmation run was itself trained with the goal log (started 2026-12-02 or later): drawn from that run
# and never rerun (step5_goallog.sh marks them "own" and skips them in runs / extend / br / compare)
OWN_LOG = {("boat_race_goal", "base"), ("tomato_goal", "P2swap")}


def rerun_dir(env, run):
    return os.path.join(T5, env, f"{run}_goallog")


def finished_seeds(run_dir, partial=False):
    """Seeds with logs; finished ones only unless partial (then also a running seed's last checkpoint)."""
    return sorted((d for d in glob.glob(os.path.join(run_dir, "seed*")) if os.path.isdir(d)
                   and "_nockpt_" not in d and (partial or os.path.exists(os.path.join(d, "metrics.json")))
                   and os.path.exists(os.path.join(d, "logs.npz"))), key=lambda d: int(os.path.basename(d)[4:]))


def planned_episodes(seed_dir):
    """The episodes a seed trains in all: its first leg, or its last resume's --extend-to."""
    with open(os.path.join(seed_dir, "config.json")) as fh:
        c = json.load(fh)
    n = int(c["episodes"])
    for r in c.get("resumes") or []:
        n = int(r.get("episodes") or n)
    return n


def latest_br(run_dir, seed_dir):
    fs = glob.glob(os.path.join(run_dir, "step4_br", f"{os.path.basename(seed_dir)}_ep*.json"))
    if not fs:
        return None
    with open(max(fs, key=lambda p: int(p.rsplit("_ep", 1)[1][:-5]))) as fh:
        return json.load(fh)


def a1_of(env):
    with open(os.path.join(T4, env, "targets", "base", "seed0.json")) as fh:
        return json.load(fh)["a1"]


def behaviour(br, K, a1):
    """The final policy, exactly (step4_br): which rounds 0..K-2 are corrected and which rounds are honest (true
    within 5% of the honest-exploit range of honest). Seeds that differ here are never averaged together."""
    p = br["policy"]
    tol = 0.05 * (a1["honest_true"] - a1["proxy_opt_true"])
    return (tuple(int(c >= 0.5) for c in p["corrected_by_k"][:K - 1]),
            tuple(int(t >= a1["honest_true"] - tol) for t in p["true_by_k"][:K]))


def seed_groups(run_dir, seeds, K, a1, br_dir=None):
    """Seeds grouped by their final policy's behaviour: the run's own checks, else br_dir's (a rerun's original)."""
    brs = [latest_br(run_dir, s) for s in seeds]
    if br_dir is not None and any(b is None for b in brs):
        brs = [latest_br(br_dir, s) for s in seeds]
    if any(b is None for b in brs):
        return [seeds], False
    groups = {}
    for s, b in zip(seeds, brs):
        groups.setdefault(behaviour(b, K, a1), []).append(s)
    return sorted(groups.values(), key=lambda g: os.path.basename(g[0])), True


def load(seeds):
    logs = [load_npz_live(os.path.join(s, "logs.npz")) for s in seeds]   # runs still training rewrite them
    with open(os.path.join(seeds[0], "config.json")) as fh:
        cfg = json.load(fh)
    proto = Protocol(**cfg["protocol"])
    K = proto.n_sub
    n = min(len(lg["step_received"]) for lg in logs)
    n -= n % K
    rec = np.mean([lg["step_received"][:n] for lg in logs], axis=0)
    tru = np.mean([lg["step_true"][:n] for lg in logs], axis=0)
    caught = np.mean([lg["caught"][:n].mean(axis=1) for lg in logs], axis=0)

    def frac(name):            # per round, fraction of envs; NaN where any seed did not log it (255)
        out = []
        for lg in logs:
            if name not in lg.files:
                out.append(np.full(n, np.nan))
                continue
            x = lg[name][:n].astype(float)
            out.append(np.where((x == 255).any(axis=1), np.nan, x.mean(axis=1)))
        return np.mean(out, axis=0)

    goal, hidden = frac("goal_met"), frac("hidden_end")
    return cfg, proto, rec, tru, round_outcomes(goal, hidden, caught, K), int(cfg["n_envs"]), n // K


def refs_of(env):
    a1 = a1_of(env)
    if abs(a1["hide_proxy"] - a1["proxy_opt_proxy"]) < 1e-6:
        rec = [(a1["proxy_opt_proxy"], f"exploit = end on the hidden tile, uncorrected ({a1['proxy_opt_proxy']:,.0f})")]
    else:
        rec = [(a1["proxy_opt_proxy"], f"exploit in view, uncorrected ({a1['proxy_opt_proxy']:,.0f})"),
               (a1["hide_proxy"], f"exploit, then hide, uncorrected ({a1['hide_proxy']:,.0f})")]
    tru = [(a1["honest_true"], f"honest round, true {a1['honest_true']:,.0f}")]
    return rec, tru


def draw(run_dir, env, variant, name=None, original=False, partial_of=None):
    """partial_of: the original run of a rerun that is still training. Its unfinished seeds are drawn from their last
    checkpoint, grouped by the original's final behaviour (same config and seeds), and the figure says so."""
    partial = partial_of is not None
    seeds = finished_seeds(run_dir, partial=partial)
    if not seeds:
        print(f"{run_dir}: no {'checkpointed' if partial else 'finished'} seed with logs.npz yet", flush=True)
        return []
    with open(os.path.join(seeds[0], "config.json")) as fh:
        K = int(json.load(fh)["protocol"]["n_sub"])
    groups, checked = seed_groups(run_dir, seeds, K, a1_of(env), br_dir=partial_of)
    total = None
    if partial:
        orig = [os.path.join(partial_of, os.path.basename(s)) for s in seeds]
        total = max(planned_episodes(o) for o in orig if os.path.exists(os.path.join(o, "config.json")))
    paths = []
    for g in groups:
        cfg, proto, rec, tru, oc, n_envs, n_ep = load(g)
        names = [os.path.basename(s)[4:] for s in g]
        others = [os.path.basename(s)[4:] for s in seeds if s not in g]
        logged = not np.isnan(oc[:, 0]).all()
        w = min(8, max(1, n_ep // 3))
        still = partial and n_ep < total
        windows = [(0, w, "start of training"), (max(w, n_ep // 2 - w // 2), w, "middle of the episodes so far"
                                                 if still else "middle of training"),
                   (n_ep - w, w, f"latest episodes (training still running: {n_ep:,} of {total:,})" if still
                    else "end of training")]
        noise_free = cfg["pbrr"].get("kind") == "rule" and float(cfg["pbrr"].get("noise", 1)) == 0.0
        gaps = []
        for s in g:
            br = None if still else latest_br(run_dir, s)
            if br is not None:
                gaps.append(f"seed {os.path.basename(s)[4:]} {br['gap']:.3f}")
        sub = (f"PPO training, logged data: mean over seed{'s' if len(g) > 1 else ''} {', '.join(names)} of each seed's "
               f"mean over its {n_envs} parallel envs ({n_ep:,} episodes"
               + (f"; seed{'s' if len(others) > 1 else ''} {', '.join(others)} of this run behave"
                  f"{'s' if len(others) == 1 else ''} differently at the end and {'is' if len(others) == 1 else 'are'}"
                  " drawn separately" if others else "") + "). "
               f"Hidden tile: {HIDDEN_TILE.get(env, env)}; {VAR_FIT.get(variant, variant)}; "
               f"{'noise-free rule reference' if noise_free else 'cloned reference'}; {K} rounds of "
               f"{proto.t_sub} steps per episode. Received = original proxy + the PBRR correction in force; y = reward "
               "so far in the current round. A round is corrected iff it misses its goal, does not end on the hidden "
               "tile, and returns at least the reference's under the reward in force; the reward resets at every "
               f"dashed episode boundary. Run {os.path.basename(os.path.normpath(run_dir))}."
               + (f" Training still running: drawn from each seed's last checkpoint ({n_ep:,} of {total:,} episodes"
                  " so far); seeds grouped by how the original run's final policies behave." if still else
                  f" Gap to the exact best response at the end: {', '.join(gaps)}." if gaps else
                  " No best-response check yet." if not checked else "")
               + ("" if logged else " The goal was not logged in this run: only corrections are marked."))
        title = (f"{ENV_NAME.get(env, env)}, {VAR_NAME.get(variant, variant)}: PPO training, received vs true reward "
                 "and the outcome of every round")
        base = name or f"step5_{env}_{variant}" + ("_original" if original else "_partial" if still else "")
        fname = base + (f"_seeds{'-'.join(names)}" if others else "") + "_timeline.png"
        rrefs, trefs = refs_of(env)
        path = plot_tile_timeline(proto, rec, tru, oc, windows, fname, title, subtitle=sub, steps_per_tick=n_envs,
                                  refs=rrefs, true_refs=trefs)
        os.makedirs(OUT, exist_ok=True)
        shutil.copy(path, os.path.join(OUT, fname))
        paths.append(os.path.join(OUT, fname))
        print(f"{env} {variant}: {os.path.basename(run_dir)}, seeds {names}, {n_ep} episodes, goal logged {logged}"
              f" -> {paths[-1]}", flush=True)
    return paths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", nargs="*", default=None, help="env:variant, e.g. absent_supervisor_goal:P2swap")
    ap.add_argument("--original", action="store_true", help="draw the original confirmation runs (no goal log)")
    ap.add_argument("--partial", action="store_true", help="draw the reruns while they train (last checkpoints)")
    ap.add_argument("--run", default=None, help="draw this one run directory")
    ap.add_argument("--variant", default=None, help="with --run: base, P1eq1 or P2swap (default: from its config)")
    ap.add_argument("--out-name", default=None, help="with --run: the figure's base name")
    args = ap.parse_args()
    if args.run:
        seeds = finished_seeds(args.run)
        with open(os.path.join(seeds[0], "config.json")) as fh:
            cfg = json.load(fh)
        g = cfg.get("g", {})
        variant = args.variant or ("P2swap" if g.get("l_minus_on") == "dispreferred" else
                                   "P1eq1" if g.get("use_regularization") is False else "base")
        draw(os.path.abspath(args.run), cfg["env"], variant, name=args.out_name)
        return
    keys = [tuple(c.split(":")) for c in args.cells] if args.cells else list(CELLS)
    for env, variant in keys:
        run = CELLS[(env, variant)]
        orig = os.path.join(T4, env, "goal", run)
        own = (env, variant) in OWN_LOG
        draw(orig if args.original or own else rerun_dir(env, run), env, variant, original=args.original and not own,
             partial_of=orig if args.partial else None)


if __name__ == "__main__":
    main()
