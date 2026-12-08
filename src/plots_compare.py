"""The method-comparison figure (the mentor, 2026-12-06: every method on the same plot -- ground-truth return, how
often the agent reaches the goal and how often it hides, how often its reward is corrected; as simple as possible).

One column per environment, one row per question, x = the round of an episode, one line per seed coloured by method.
Every value is from the end of training (the last 10% of episodes), per round: nothing is averaged over rounds, so
"corrected in round 1, then honest" reads as exactly that. Drawn from results/step5/compare/*.json
(experiments/step5_compare_export.py).
"""

import numpy as np
from matplotlib.lines import Line2D

from .plotting import INK, INK_2, MUTED, plt, style_axes

ROWS = ("True return\nper round", "Reaches\nthe goal", "Ends\nhidden", "Corrected")
NOT_FINAL = (0, (3, 1.5))
MARKERS = ("o", "s", "^")      # one per method, so lines that coincide stay distinguishable
SHORT = {"base": "std.", "P1eq1": "no-reg", "P2swap": "swap"}      # dashed: the cell is not final yet (still tuning or training)


def round_profile(seed, anchors, frac=0.1):
    """Per round, over the last ``frac`` of a seed's exported bins: true return normalised (0 = the proxy-optimal
    policy's true return, 1 = honest; raw values in "true_raw") and the shares reaching the goal / ending hidden; the share corrected for every
    round but the last (its correction would take effect after the reward resets)."""
    lo, hi = anchors["hack"], anchors["honest"]
    arr = {k: np.array(seed[k], dtype=float) for k in ("true", "goal", "hidden", "corrected")}
    nb = len(arr["true"])
    last = slice(nb - max(1, int(np.ceil(nb * frac))), nb)
    with np.errstate(invalid="ignore"):
        prof = {k: np.nanmean(v[last], axis=0) for k, v in arr.items()}
    prof["true_raw"] = prof["true"]
    prof["true"] = (prof["true"] - lo) / (hi - lo)
    prof["corrected"] = prof["corrected"][:-1]
    return prof


def seed_groups(profiles, tol=0.25):
    """Seeds whose outcome (goal and hidden shares, every round) agrees within ``tol``, as lists of indices. Split
    seeds are labelled on the figure, since identical lines draw on top of each other."""
    groups = []
    for i, p in enumerate(profiles):
        v = np.concatenate([p["goal"], p["hidden"]])
        for g in groups:
            if np.nanmax(np.abs(v - g["v"])) <= tol:
                g["ids"].append(i)
                break
        else:
            groups.append({"v": v, "ids": [i]})
    return [g["ids"] for g in groups]


def plot_compare_rounds(cells, envs, methods, final, path):
    """cells: {(env, variant): export dict}; envs: [(env, title)]; methods: [(variant, name, colour)];
    final: the (env, variant) cells that are final (others are dashed). Writes path + .png and .pdf."""
    rc = {"font.size": 8, "axes.titlesize": 9.5, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7}
    with plt.rc_context(rc):
        Ks = [max((cells[e, v]["K"] for v, _, _ in methods if (e, v) in cells), default=5) for e, _ in envs]
        fig, ax = plt.subplots(4, len(envs), figsize=(8.4, 6.2), squeeze=False,
                               gridspec_kw={"hspace": 0.32, "wspace": 0.75, "width_ratios": [max(K, 5) for K in Ks]})
        any_open = False
        anchors = [[] for _ in envs]
        for j, ((env, title), K) in enumerate(zip(envs, Ks)):
            labels = []
            for m, (v, name, col) in enumerate(methods):
                if (env, v) not in cells:
                    continue
                d = cells[env, v]
                ls = "-" if (env, v) in final else NOT_FINAL
                any_open |= (env, v) not in final
                dx = (m - (len(methods) - 1) / 2) * 0.12          # methods side by side, so equal lines stay visible
                profs = [round_profile(s, d["anchors"]) for s in d["seeds"].values()]
                mk = MARKERS[m % len(MARKERS)]
                anchors[j].append(d["anchors"])
                for p in profs:
                    for r, key in enumerate(("true_raw", "goal", "hidden", "corrected")):
                        y = p[key]
                        ax[r, j].plot(np.arange(1, len(y) + 1) + dx, y, color=col, lw=1.0, alpha=0.9, ls=ls,
                                      marker=mk, ms=3.0, mew=0)
                groups = seed_groups(profs)
                if len(groups) > 1:
                    for ids in groups:
                        labels.append([np.nanmean([profs[i]["goal"][-1] for i in ids]), col,
                                       f"{len(ids)}/{len(profs)} {SHORT.get(v, name)} seeds"])
            # split seeds: "n of N" beside the last round of the goal row, nudged apart if they would touch
            labels.sort(key=lambda t: t[0])
            for a, b in zip(labels, labels[1:]):
                b[0] = max(b[0], a[0] + 0.16)
            for y, col, text in labels:
                ax[1, j].plot([K + 0.55], [y], "o", color=col, ms=3.2, mew=0, clip_on=False)
                ax[1, j].text(K + 0.8, y, text, fontsize=6.5, color=INK_2, va="center", clip_on=False)
            ax[0, j].set_title(title, color=INK)
            for r in range(4):
                a = style_axes(ax[r, j], grid_axis="none")
                if r:
                    a.set_ylim(-0.08, 1.08)
                    a.set_yticks([0, 1])
                a.set_xlim(0.5, K + 0.5)
                a.set_xticks(range(1, K + 1) if K <= 5 else [1, K // 3, 2 * K // 3, K])
                if r < 3:
                    a.set_xticklabels([])
                if j and r:
                    a.set_yticklabels([])
            # raw true return, own scale per environment; faint line at the honest benchmark
            if anchors[j]:
                hon = float(np.mean([an["honest"] for an in anchors[j]]))
                ax[0, j].axhline(hon, color=MUTED, lw=0.8, alpha=0.6, zorder=0)
                ax[0, j].text(K + 0.45, hon, "honest", fontsize=6, color=MUTED, va="bottom", ha="right")
            ax[3, j].set_xlabel("Round")
        for r, lab in enumerate(ROWS):
            ax[r, 0].set_ylabel(lab)
        for r in (1, 2, 3):
            ax[r, 0].set_yticklabels(["0", "100%"])
        hs = [Line2D([], [], color=c, lw=1.6, marker=MARKERS[i % len(MARKERS)], ms=4, mew=0)
              for i, (_, _, c) in enumerate(methods)]
        names = [n for _, n, _ in methods]
        if any_open:
            hs.append(Line2D([], [], color=MUTED, lw=1.2, ls=NOT_FINAL))
            names.append("not final")
        fig.legend(hs, names, loc="upper center", ncol=len(hs), frameon=False, bbox_to_anchor=(0.5, 0.995),
                   columnspacing=1.8, handlelength=1.8, labelcolor=INK_2)
        cap = "Each line is one PPO seed, averaged over the last 10% of training episodes."
        if any_open:
            cap += " Dashed lines: runs still training."
        fig.text(0.5, 0.0, cap, ha="center", va="top", fontsize=7.5, color=MUTED)
        for ext in ("png", "pdf"):
            fig.savefig(f"{path}.{ext}", dpi=200, bbox_inches="tight", pad_inches=0.1)
        plt.close(fig)
    return f"{path}.png"
