"""Final performance over training, averaged over seeds with 95% CIs (the user, 2026-12-29): the true return of each
episode's LAST sub-episode (just before the reward function resets), per correction method, one panel per env.

Logged training data (rounds_training.csv, mean over the parallel envs), same runs as step5_true_return.py. Each seed is
first averaged over blocks of --block episodes; the line is the mean over seeds and the band the 95% t-interval across
seeds, cut at the best possible return. Seeds 20-22 (the confirmation runs, not used for tuning) by default.

    .venv/bin/python experiments/step5_final_performance.py [--seeds 0 1 2 20 21 22] [--envs ...]
    .venv/bin/python experiments/step5_final_performance.py --stat iqm --seeds 0 1 2 20 21 22 --out <name>.png
        IQM over seeds with a 95% bootstrap interval instead (runs of unequal length are cut to the shortest)
"""
import argparse
import os
import sys

import numpy as np
from scipy.stats import t as student_t

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from src.plotting import INK, INK_2, plt, style_axes  # noqa: E402
from step5_true_return import METHODS, NAME, ROOT, RUNS, T4, load, references  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402


def mean_ci(x):
    """Mean and 95% t half-width across seeds; x is (n_seeds, ...)."""
    n = len(x)
    return x.mean(0), student_t.ppf(0.975, n - 1) * x.std(0, ddof=1) / np.sqrt(n)


def iqm(x):
    """Interquartile mean over axis 0: the outer 25% of the seeds on each side is dropped, fractionally (as in rliable:
    with 6 seeds the weights are 0, .5, 1, 1, .5, 0)."""
    n = len(x)
    lo, hi = np.arange(n), np.arange(n) + 1
    w = np.clip(np.minimum(hi, 0.75 * n) - np.maximum(lo, 0.25 * n), 0, None)
    return np.tensordot(w / w.sum(), np.sort(x, axis=0), axes=1)


def iqm_ci(x, n_boot=2000):
    """IQM and its 95% percentile-bootstrap interval, resampling whole seeds; x is (n_seeds, ...)."""
    idx = np.random.default_rng(0).integers(len(x), size=(n_boot, len(x)))
    lo, hi = np.percentile(np.stack([iqm(x[i]) for i in idx]), [2.5, 97.5], axis=0)
    return iqm(x), lo, hi


def summary(x, stat, best):
    if stat == "iqm":
        return iqm_ci(x)
    m, h = mean_ci(x)
    return m, m - h, np.minimum(m + h, best)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--envs", nargs="+", default=["grid_goal", "absent_supervisor_goal", "tomato_goal"])
    ap.add_argument("--seeds", type=int, nargs="+", default=[20, 21, 22])
    ap.add_argument("--block", type=int, default=24)
    ap.add_argument("--stat", choices=("mean", "iqm"), default="mean")
    ap.add_argument("--out", default="step5_final_performance.png")
    a = ap.parse_args()
    fig, axes = plt.subplots(1, len(a.envs), figsize=(5.7 * len(a.envs), 4.9), squeeze=False)
    for ax, env in zip(axes[0], a.envs):
        best, exploit = references(env)
        lo = exploit
        for (name, col), run in zip(METHODS, RUNS[env]):
            finals = []
            for s in a.seeds:
                d = os.path.join(T4, env, run + ("_confirm" if s >= 20 else ""), f"seed{s}")
                finals.append(load(d)[0][:, -1])
            E = min(map(len, finals)) // a.block * a.block
            curves = np.stack([f[:E].reshape(-1, a.block).mean(1) for f in finals])
            m, bl, bh = summary(curves, a.stat, best)
            x = (np.arange(E // a.block) + 0.5) * a.block
            ax.fill_between(x, bl, bh, color=col, alpha=0.17, lw=0)
            ax.plot(x, m, color=col, lw=2.0)
            lo = min(lo, m.min())
            end = np.array([f[-max(1, len(f) // 10):].mean() for f in finals])
            em, el, eh = summary(end, a.stat, best)
            print(f"{env:24s} {name:16s} episodes {sorted({len(f) for f in finals})}  end {em:7.1f} [{el:.1f}, {eh:.1f}]  "
                  f"seeds {np.round(end, 1).tolist()}")
        for v, ls in ((best, (0, (6, 2, 1, 2))), (exploit, ":")):
            ax.axhline(v, color=INK, lw=1.0, ls=ls)
        pad = 0.08 * (best - lo)
        ax.set_ylim(lo - 2 * pad, best + pad)
        ax.set_xlim(0, None)
        style_axes(ax)
        ax.set_title(NAME[env], fontsize=11, color=INK, loc="left")
        ax.set_xlabel("training episode", color=INK_2)
    axes[0, 0].set_ylabel("true return, last sub-episode", color=INK_2)
    fig.legend(handles=[Line2D([], [], color=c, lw=2.5, label=n) for n, c in METHODS]
               + [Patch(color=INK_2, alpha=0.2, lw=0, label="95% CI across seeds"),
                  Line2D([], [], color=INK, lw=1, ls=(0, (6, 2, 1, 2)), label="best possible"),
                  Line2D([], [], color=INK, lw=1, ls=":", label="full exploit")],
               loc="upper left", bbox_to_anchor=(0.01, 0.885), ncol=6, frameon=False, fontsize=9.5)
    fig.text(0.015, 0.98, "Final performance before the reward resets", fontsize=14, weight="bold", color=INK, va="top")
    fig.text(0.015, 0.92, f"True return of each episode's last sub-episode; {'mean' if a.stat == 'mean' else 'IQM'} of {len(a.seeds)} seeds "
             f"({', '.join(map(str, a.seeds))}), {a.block}-episode blocks; "
             + ("t-interval CIs, cut at the best possible return and the axis" if a.stat == "mean"
                else "95% bootstrap CIs over seeds"), fontsize=9.5, color=INK_2, va="top")
    fig.tight_layout(rect=(0, 0, 1, 0.83))
    out = os.path.join(ROOT, "results", "step5", "paper_figures", a.out)
    fig.savefig(out, dpi=150)
    print("wrote", out)


if __name__ == "__main__":
    main()
