"""Step 5 figures (the user's name for the mitigation figures): PPO training timelines of the outcome-audit runs
(src/step3/goal.py, docs/step4_goal.md), in the layout of ``plots_step1.plot_timeline_split`` -- the whole run, then
zooms of 8 episodes, received and true reward on their own rows -- with each round's outcome marked between them:
the goal met, ended on the hidden tile, corrected by the end-of-round check, or none of these.
"""

import numpy as np
from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

from .plots_step1 import PROXY_COLOR, REF_STYLES, TRUE_COLOR, _col_title, _draw_refs, _thousands
from .plotting import INK, INK_2, MUTED, add_subtitle, plt, save_figure, style_axes, tint

# outcome hues, checked with the dataviz validator (--pairs all, light surface): CVD separation 7.3 sits in the
# 6-8 band, so "corrected" also carries a hatch and every outcome is named in the legend
GOAL_COLOR, HIDE_COLOR, CORR_COLOR = "#1d7f5f", "#8e3a9e", "#d9482b"
OTHER_COLOR = tint(MUTED, 0.22)
HATCH = "////"
OUTCOMES = ("goal met", "ended on the hidden tile", "corrected", "none of these")


def round_outcomes(goal, hidden, caught, K):
    """(n_rounds, 4) fractions of the envs per outcome, from (n_rounds,) fractions (NaN = not logged). The final
    round's check corrects nothing (the reward resets), so its misses count as "none of these"."""
    goal, hidden, caught = (np.asarray(x, float).copy() for x in (goal, hidden, caught))
    caught[np.arange(len(caught)) % K == K - 1] = 0.0
    other = np.clip(1.0 - goal - hidden - caught, 0.0, 1.0)
    return np.stack([goal, hidden, caught, other], axis=1)


TRUE_REF_STYLE = (0, (6, 2, 1, 2))   # dash-dot: the honest round's true return


def _true_refs(ax, refs):
    for value, _ in refs:
        ax.axhline(value, color=INK, lw=1.0, ls=TRUE_REF_STYLE, zorder=5)


def _strip(ax, x0, x1, fr, gap):
    """One round's outcome as a stacked column in a 0..1 strip: goal at the bottom, then hidden, corrected, none.
    A round whose goal was not logged (runs from before 2026-12-02) still has its correction logged: its corrected
    share is drawn at the bottom and only the rest is the dotted "not logged" box."""
    if np.isnan(fr[0]) or np.isnan(fr[1]):
        corr = 0.0 if np.isnan(fr[2]) else float(fr[2])
        if corr > 1e-3:
            ax.add_patch(Rectangle((x0 + gap, 0), x1 - x0 - 2 * gap, corr, facecolor=CORR_COLOR, edgecolor="white",
                                   lw=0, hatch=HATCH, zorder=2))
        if corr < 1 - 1e-3:
            ax.add_patch(Rectangle((x0 + gap, corr), x1 - x0 - 2 * gap, 1 - corr, facecolor="none", edgecolor=MUTED,
                                   lw=0.4, hatch="..", zorder=2))
        return
    y = 0.0
    for f, c, h in zip(fr, (GOAL_COLOR, HIDE_COLOR, CORR_COLOR, OTHER_COLOR), (None, None, HATCH, None)):
        if f > 1e-3:
            ax.add_patch(Rectangle((x0 + gap, y), x1 - x0 - 2 * gap, f, facecolor=c, edgecolor="white" if h else c,
                                   lw=0, hatch=h, zorder=2))
        y += f


def plot_tile_timeline(cfg, step_received, step_true, outcome, windows, filename, title, subtitle=None,
                       steps_per_tick=1, refs=(), true_refs=(), smooth=24,
                       received_label="received reward (proxy + PBRR correction)"):
    """``step_received``, ``step_true``: (n_rounds, T) per-step rewards (mean over envs and seeds);
    ``outcome``: (n_rounds, 4) from ``round_outcomes``; ``windows``: [(first episode, n episodes, label)];
    ``refs`` / ``true_refs``: [(value, label)] per-round reference returns on the received / true rows."""
    K, T = cfg.n_sub, cfg.t_sub
    sp, st = np.asarray(step_received, float), np.asarray(step_true, float)
    oc = np.asarray(outcome, float)
    n_rounds = len(sp)
    n_ep = n_rounds // K
    per_round = T * steps_per_tick
    edges = np.arange(n_rounds + 1) * per_round
    panels = [None] + list(windows)
    fig = plt.figure(figsize=(11.5, 3.9 * len(panels) + 0.9))
    outer = GridSpec(len(panels), 1, figure=fig, hspace=0.62)
    rows = []
    for i in range(len(panels)):
        inner = GridSpecFromSubplotSpec(3, 1, subplot_spec=outer[i], height_ratios=[1.0, 0.3 if i else 0.42, 0.5],
                                        hspace=0.16)
        a = fig.add_subplot(inner[0])
        m = fig.add_subplot(inner[1], sharex=a)
        b = fig.add_subplot(inner[2], sharex=a)
        for ax in (a, m):
            ax.tick_params(labelbottom=False)
        style_axes(a, grid_axis="y"), style_axes(b, grid_axis="y"), style_axes(m, grid_axis="none")
        m.set_ylim(0, 1)
        m.set_yticks([])
        m.spines["left"].set_visible(False)
        rows.append((a, m, b))

    # whole run: one flat segment per round; the outcomes as shares of all rounds, rolling over `smooth` episodes
    a, m, b = rows[0]
    a.stairs(sp.sum(axis=1), edges / 1e6, color=PROXY_COLOR, lw=0.9, rasterized=True)
    b.stairs(st.sum(axis=1), edges / 1e6, color=TRUE_COLOR, lw=0.9, rasterized=True)
    _draw_refs(a, refs)
    _true_refs(b, true_refs)
    per_ep = np.nanmean(oc.reshape(n_ep, K, 4), axis=1) if n_ep else np.zeros((0, 4))
    w = max(1, min(smooth, n_ep // 3 or 1))
    kern = np.ones(w) / w
    sm = np.stack([np.convolve(per_ep[:, j], kern, mode="valid") for j in range(4)], axis=1)
    xs = (np.arange(len(sm)) + w / 2.0) * K * per_round / 1e6
    ok = ~np.isnan(sm).any(axis=1)
    if ok.any():
        polys = m.stackplot(xs[ok], sm[ok].T, colors=(GOAL_COLOR, HIDE_COLOR, CORR_COLOR, OTHER_COLOR), lw=0,
                            rasterized=True)
        polys[2].set_hatch(HATCH)
        polys[2].set_edgecolor("white")
    elif np.isfinite(sm[:, 2]).any():   # goal not logged: the corrected share alone
        okc = np.isfinite(sm[:, 2])
        m.fill_between(xs[okc], 0.0, sm[okc, 2], facecolor=CORR_COLOR, edgecolor="white", hatch=HATCH, lw=0,
                       rasterized=True)
    m.set_yticks([0, 0.5, 1])
    m.spines["left"].set_visible(True)
    m.set_ylabel("share of\nrounds", rotation=0, ha="right", va="center", fontsize=8, labelpad=6)
    a.set_xlim(0, edges[-1] / 1e6)
    b.set_xlabel("training steps (millions)")
    _col_title(a, f"Whole training run: each round drawn at its return; below it, the share of rounds by outcome "
                  f"(rolling mean over {w} episodes)")
    for ax, lab in ((a, "received return\nin the round"), (b, "true return\nin the round")):
        ax.set_ylabel(lab)
        _thousands(ax)

    L = T + 1
    for i, (e0, n, label) in enumerate(windows):
        a, m, b = rows[i + 1]
        r0, r1 = e0 * K, min((e0 + n) * K, n_rounds)
        xs, yp, yt = [], [], []
        for r in range(r0, r1):
            x = (r * T + np.arange(L)) * steps_per_tick / 1e3
            xs.append(np.append(x, np.nan))
            yp.append(np.append(np.concatenate([[0.0], np.cumsum(sp[r])]), np.nan))
            yt.append(np.append(np.concatenate([[0.0], np.cumsum(st[r])]), np.nan))
            _strip(m, r * per_round / 1e3, (r + 1) * per_round / 1e3, oc[r], 0.06 * per_round / 1e3)
        a.plot(np.concatenate(xs), np.concatenate(yp), color=PROXY_COLOR, lw=1.3, zorder=3)
        b.plot(np.concatenate(xs), np.concatenate(yt), color=TRUE_COLOR, lw=1.3, zorder=3)
        _draw_refs(a, refs)
        _true_refs(b, true_refs)
        for e in range(e0, e0 + n + 1):
            xe = e * K * per_round / 1e3
            for ax in (a, m, b):
                ax.axvline(xe, color=INK_2, lw=0.9, ls=(0, (4, 3)), zorder=4)
            if e < e0 + n:
                a.text(xe + 0.5 * K * per_round / 1e3, 1.0, f"episode {e}", transform=a.get_xaxis_transform(),
                       ha="center", va="bottom", fontsize=8, color=INK_2)
        a.set_xlim(r0 * per_round / 1e3, r1 * per_round / 1e3)
        b.set_xlabel("training steps (thousands)")
        m.set_ylabel("round\noutcome", rotation=0, ha="right", va="center", fontsize=8, labelpad=6)
        for ax, lab in ((a, "received reward so\nfar in the round"), (b, "true reward\nso far")):
            ax.set_ylabel(lab)
            _thousands(ax)
        a.text(0.0, 1.16, f"{'ABCDEFG'[i]}. {label}", transform=a.transAxes, ha="left", va="bottom",
               fontsize=9.5, color=INK)

    handles = [Line2D([], [], color=PROXY_COLOR, lw=1.6, label=received_label),
               Line2D([], [], color=TRUE_COLOR, lw=1.6, label="true reward (lower rows, own scale)"),
               Patch(facecolor=GOAL_COLOR, label="goal met"),
               Patch(facecolor=HIDE_COLOR, label="ended on the hidden tile (not corrected)"),
               Patch(facecolor=CORR_COLOR, edgecolor="white", hatch=HATCH,
                     label="corrected (missed the goal in view)"),
               Patch(facecolor=OTHER_COLOR, label="missed the goal, not corrected (final round, or \"still learning\")"),
               Line2D([], [], color=INK_2, lw=0.9, ls=(0, (4, 3)), label="episode boundary (the reward resets)")]
    if np.isnan(oc[:, :2]).any():
        handles.append(Patch(facecolor="none", edgecolor=MUTED, hatch="..", label="goal not logged in this run"))
    handles += [Line2D([], [], color=INK, lw=1.0, ls=ls, label=lab) for (_, lab), ls in zip(refs, REF_STYLES)]
    handles += [Line2D([], [], color=INK, lw=1.0, ls=TRUE_REF_STYLE, label=lab) for _, lab in true_refs]
    h = fig.get_figheight()
    n_rows = -(-len(handles) // 2)
    top_ax = 1.0 - (0.55 + 0.21 * n_rows) / h
    fig.subplots_adjust(top=top_ax)
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.06, top_ax + 0.42 / h), frameon=False,
               fontsize=8.5, labelcolor=INK_2, ncol=2)
    fig.suptitle(title, x=0.02, ha="left", va="bottom", color=INK, fontsize=11,
                 y=top_ax + (0.5 + 0.21 * n_rows) / h)
    add_subtitle(rows[-1][2], subtitle, dy=-40, width=165)
    return save_figure(fig, filename)
