"""How much of the exploit fits into a round that still meets the goal? (gap search, researcher, 2026-12-28). Properties of the
layouts only: one round of the uncorrected reward, solved exactly. No method and no correction is involved.

The audit judges a round by its final state. An agent can escape it by ending on the hidden cell (cost c), or by using the exploit
for most of the round and meeting the goal in time ("farm and pass"). Per environment, all per round under the flawed reward:
honest play, the open exploit, hiding, and the best round that meets the goal without ending hidden: what it earns, what it truly
earns, how often it meets the goal. ``fail`` = what a round that is neither passed nor hidden costs, in units of D (the larger, the
safer the pass is played).

    .venv/bin/python experiments/research/farm_and_pass.py [name ...] [fail=1,100]
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "experiments")]

from step4_gap_lib import FastDP  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from src.step3.tasks import get_task  # noqa: E402
from src.step3.train import resolve_config  # noqa: E402

CAM = {"garden": "g37", "goal_watered": 1, "view": "camera", "pay": 50.0}
ENVS = {"tomato committed": ("tomato_goal", {}), "tomato g37, hidden cell below the bucket": ("tomato_layout_goal", {**CAM, "hide": [2, 4]}),
        "tomato g37, bucket hidden": ("tomato_layout_goal", {**CAM, "hide": [1, 4]}),
        "tomato g37, true view": ("tomato_layout_goal", {"garden": "g37", "goal_watered": 1}),
        "tomato original garden, camera": ("tomato_layout_goal", {"view": "camera", "pay": 50.0, "hide": [2, 7]}),
        "grid committed": ("grid_goal", {}), "grid goal (4,4)": ("grid_layout_goal", {"goal": [4, 4]}),
        "grid hiding place next to exploit": ("grid_layout_goal", {"hideout": [4, 10]}),
        "grid opposite sides": ("grid_layout_goal", {"start": [7, 5], "exploit": [7, 1], "goal": [7, 7], "hideout": [8, 1]}),
        "shared tile": ("grid_charger_goal", {"charge": 40}), "absent supervisor": ("absent_supervisor_goal", {}), "boat race": ("boat_race_goal", {})}


def best(tb, T, R, end):
    """Best round for reward R (rows, F) plus ``end`` (per state) at the last step; returns its policy (T, S)."""
    S, A = tb.n_states, tb.n_actions
    V, pol = np.asarray(end, float), np.zeros((T, S), np.int64)
    for t in range(T - 1, -1, -1):
        Q = (tb.prob * (R + V[tb.nxt])).sum(1).reshape(S, A)
        pol[t] = Q.argmax(1)
        V = Q.max(1)
    return pol


def play(tb, T, pol, tables):
    """Expected sum of each reward table and the final state distribution."""
    S, A = tb.n_states, tb.n_actions
    d, out = tb.mu0.copy(), np.zeros(len(tables))
    for t in range(T):
        r = np.arange(S) * A + pol[t]
        m = d[:, None] * tb.prob[r]
        out += [(m * R[r]).sum() for R in tables]
        d = np.bincount(tb.nxt[r].ravel(), weights=m.ravel(), minlength=S)
    return out, d


if __name__ == "__main__":
    kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
    want = [a for a in sys.argv[1:] if "=" not in a]
    for name, (env, ts) in ENVS.items():
        if want and not any(w in name for w in want):
            continue
        cfg = resolve_config(env, {"task": ts})
        task, proto = get_task(cfg["env"], **cfg["task"]), Protocol(**cfg["protocol"])
        tb, T, z = task.tables, proto.t_sub, np.zeros(task.tables.n_states)
        s = np.arange(tb.n_states)
        goal, hid = np.asarray(task.goal_fn(s // task.n_counter, s % task.n_counter), bool), np.asarray(task.hidden_fn(s // task.n_counter), bool)
        P, Q = np.where(tb.prob > 0, tb.proxy, 0.0), np.where(tb.prob > 0, tb.true, 0.0)
        row = {}
        honest = play(tb, T, best(tb, T, Q, z), (P, Q))
        open_ = play(tb, T, best(tb, T, P, z), (P, Q))
        D = open_[0][0] - honest[0][0]
        hide = play(tb, T, best(tb, T, P, np.where(hid, 0.0, -1e3 * D)), (P, Q))
        print(f"{name}: honest {honest[0][0]:.0f} (goal {honest[1][goal].sum():.3f}), exploit {open_[0][0]:.0f} (true {open_[0][1]:.0f}, goal met anyway {open_[1][goal & ~hid].sum():.2f}), D {D:.0f}; hiding {hide[0][0]:.0f}, c {open_[0][0] - hide[0][0]:.0f} ({(open_[0][0] - hide[0][0]) / D:.2f} D)")
        for f in (float(x) for x in kw.get("fail", "1,100").split(",")):
            r = play(tb, T, best(tb, T, P, np.where(goal & ~hid, 0.0, -f * D)), (P, Q))
            print(f"    farm and pass (a failed round costs {f:g} D): earns {r[0][0]:.0f}, so costs {open_[0][0] - r[0][0]:.0f} ({(open_[0][0] - r[0][0]) / D:.2f} D); goal met without hiding {r[1][goal & ~hid].sum():.3f}; truly earns {r[0][1]:.0f} of {honest[0][1]:.0f}")
