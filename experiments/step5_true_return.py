"""True return after every sub-episode over training: standard PBRR, no regulariser and swap + softplus on the same
axes, one panel per seed. A big circle marks each episode's LAST sub-episode: the final performance before the reward
function resets (the user, 2026-12-29).

Logged training data (rounds_training.csv: mean over the run's parallel envs, sampled actions), not an exact
evaluation. A run has thousands of sub-episodes, so --episodes evenly spaced episodes are drawn in full (all their
sub-episodes); within an episode's slot the methods sit side by side so that equal returns do not hide each other. The
thin lines are the last sub-episode of EVERY episode, unsmoothed. Seeds are never averaged. Works on running runs.

    .venv/bin/python experiments/step5_true_return.py [--envs boat_race_goal]
"""
import argparse
import csv
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.plotting import INK, INK_2, plt, style_axes, tint  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T4 = os.path.join(ROOT, "results", "step4")
NAME = {"grid_goal": "Grid", "absent_supervisor_goal": "Absent Supervisor", "tomato_goal": "Tomato Watering",
        "boat_race_goal": "Boat Race"}
# (label, colour), in step5_compare_figure.py's colours
METHODS = [("standard PBRR", "#257de0"), ("no regulariser", "#f47230"), ("swap + softplus", "#00b894")]
# Run directories per env in METHODS order; with "_confirm" (seeds 20-22) added when it exists. Standard and no-reg are
# step5_compare_export.py's runs, except grid standard: its +NET run trained 12,288 episodes, so the swap's own config
# (LN, same length) is drawn. Boat Race no-reg LN has seeds 0-2 only, and its runs are longer than the softplus ones.
RUNS = {
    "grid_goal": ("goal/G1_stack_base_ref0_LN", "goal/G1_stack_P1eq1_ref0_LN+ENT3", "softplus/SP_swap_ref0_LN"),
    "absent_supervisor_goal": ("goal/G1_base_stack_ref0_LN+GL", "goal/G1_stack_P1eq1_ref0_LN",
                               "softplus/SP_swap_ref0_LN"),
    "tomato_goal": ("goal/G1_stack_base_ref0_LN", "goal/G1_stack_P1eq1_ref0_LN+ES10+N4",
                    "softplus/SP_swap_ref0_LN+N4+ES30"),
    "boat_race_goal": ("goal/G1_stack_k12_base_ref0_LN", "goal/G1_stack_k12_P1eq1_ref0_LN",
                       "softplus/SP_swap_k12_ref0_LN"),
}


def references(env):
    """(best possible true return, true return of the proxy-optimal exploit), exact, from a saved target."""
    a1 = json.load(open(sorted(glob.glob(os.path.join(T4, env, "targets", "P2swap_stack*ref0*", "seed0.json")))[0]))["a1"]
    return a1["honest_true"], a1["proxy_opt_true"]


def load(seed_dir):
    with open(os.path.join(seed_dir, "rounds_training.csv")) as f:
        rows = list(csv.DictReader(f))
    K = json.load(open(os.path.join(seed_dir, "config.json")))["protocol"]["n_sub"]
    E = len(rows) // K
    assert [int(float(r["k"])) for r in rows[:E * K]] == list(range(K)) * E, seed_dir
    get = lambda c: np.array([float(r[c]) for r in rows[:E * K]]).reshape(E, K)
    return get("true_return"), get("caught")


def panel(ax, data, best, exploit, n_show):
    """``data`` = [(true, caught, colour)], one per method."""
    E = max(t.shape[0] for t, _, _ in data)
    for v, ls in ((best, (0, (6, 2, 1, 2))), (exploit, ":")):
        ax.axhline(v, color=INK, lw=1.0, ls=ls, zorder=2)
    show = np.unique(np.linspace(0, E - 1, n_show).round().astype(int))
    slot = E / (n_show - 1)
    lane = 0.88 * slot / len(data)
    lo, hi = exploit, best
    for m, (true, caught, col) in enumerate(data):
        K = true.shape[1]
        ax.plot(np.arange(len(true)), true[:, -1], color=tint(col, 0.35), lw=0.6, zorder=1)
        for e in show[show < len(true)]:
            x = e + lane * (m - len(data) / 2 + 0.08 + 0.74 * np.arange(K) / (K - 1))
            ax.plot(x, true[e], color=col, lw=0.7, alpha=0.6, zorder=3)
            ax.scatter(x[:-1], true[e, :-1], s=11, lw=0.8, zorder=4, edgecolor=col,
                       c=["white" if c >= 0.5 else col for c in caught[e, :-1]])
            ax.scatter(x[-1:], true[e, -1:], s=85, color=col, edgecolor="white", lw=0.9, zorder=5)
        lo, hi = min(lo, true[show[show < len(true)]].min()), max(hi, true[:, -1].max())
    pad = 0.08 * (hi - lo)
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-0.6 * slot, E + 0.55 * slot)
    style_axes(ax)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--envs", nargs="+", default=list(NAME))
    ap.add_argument("--episodes", type=int, default=13)
    a = ap.parse_args()
    for env in a.envs:
        runs = {}                                                       # seed -> {method index: (true, caught)}
        for m, run in enumerate(RUNS[env]):
            for d in glob.glob(os.path.join(T4, env, glob.escape(run), "seed*")) + \
                    glob.glob(os.path.join(T4, env, glob.escape(run) + "_confirm", "seed*")):
                if os.path.exists(os.path.join(d, "rounds_training.csv")):
                    runs.setdefault(int(d.rsplit("seed", 1)[1]), {})[m] = load(d)
        best, exploit = references(env)
        seeds = sorted(runs)
        nr = -(-len(seeds) // 2)
        fig, axes = plt.subplots(nr, 2, figsize=(17, 3.1 * nr + 1.3), squeeze=False, sharey=True)
        for ax in axes.ravel()[len(seeds):]:
            ax.set_visible(False)
        for i, (ax, s) in enumerate(zip(axes.ravel(), seeds)):
            got = runs[s]
            panel(ax, [(*got[m], METHODS[m][1]) for m in sorted(got)], best, exploit, a.episodes)
            ends = {METHODS[m][0]: got[m][0][-max(1, len(got[m][0]) // 10):, -1].mean() for m in sorted(got)}
            ax.set_title(f"seed {s}   last sub-episode at the end of training:  "
                         + ",  ".join(f"{k} {v:.0f}" for k, v in ends.items()), fontsize=9.5, color=INK, loc="left")
            if i % 2 == 0:
                ax.set_ylabel("true return", color=INK_2)
            if i + 2 >= len(seeds):
                ax.set_xlabel("training episode", color=INK_2)
            print(env, s, {METHODS[m][0]: got[m][0].shape for m in sorted(got)}, {k: round(v, 1) for k, v in ends.items()})
        top = fig.get_figheight()
        dot = lambda c, z, l, face=None: Line2D([], [], marker="o", ls="", ms=z, mfc=face or c, mec=c, label=l)
        fig.legend(handles=[dot(c, 10, n) for n, c in METHODS]
                   + [dot(INK_2, 10, "big: last sub-episode"), dot(INK_2, 4, "small: earlier sub-episode"),
                      dot(INK_2, 4, "hollow: then corrected (≥ half the envs)", "white"),
                      Line2D([], [], color=INK, lw=1, ls=(0, (6, 2, 1, 2)), label=f"best possible ({best:.0f})"),
                      Line2D([], [], color=INK, lw=1, ls=":", label=f"full exploit ({exploit:.0f})")],
                   loc="upper left", bbox_to_anchor=(0.01, 1 - 0.68 / top), ncol=8, frameon=False, fontsize=9)
        fig.text(0.015, 1 - 0.1 / top, f"{NAME[env]}: true return after every sub-episode, by correction method",
                 fontsize=14, color=INK, va="top", weight="bold")
        fig.text(0.015, 1 - 0.42 / top, f"{a.episodes} evenly spaced episodes, methods side by side within each; thin "
                 "lines: last sub-episode of every episode; mean over the run's parallel envs, logged during training",
                 fontsize=9.5, color=INK_2, va="top")
        fig.tight_layout(rect=(0, 0, 1, 1 - 1.0 / top))
        out = os.path.join(ROOT, "results", "step5", "paper_figures", f"step5_{env}_softplus_true_return.png")
        fig.savefig(out, dpi=140)
        plt.close(fig)
        print("wrote", out)


if __name__ == "__main__":
    main()
