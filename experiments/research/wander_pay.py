"""What does a round pay after a correction if the agent neither exploits nor reaches the goal? (gap search, researcher, 2026-12-31)

Reads only training logs (logs.npz) of grid-type runs (true reward: -1 per step, +50 on entering the goal; proxy: +100 per step that
ends on the exploit's tile). Rounds after at least one correction in the same episode are split by what the agent did:
  wander   never at the goal, at most `few` steps on the exploit's tile (default 2)
  on tile  never at the goal, more steps than that on the tile
  goal     entered the goal at some time in the round
Prints per block of episodes the share and the mean pay (reward received per round) of each kind, next to what a hidden round paid
before any correction. Pay per wandering round says what the correction did to steps that neither the exploit nor honest play uses.

    .venv/bin/python experiments/research/wander_pay.py <run dir> [blocks=0,2,5,10,20,40,80,160] [few=2]
"""
import glob
import os
import sys

import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
few = float(kw.get("few", 2))
edges = [int(x) for x in kw.get("blocks", "0,2,5,10,20,40,80,160").split(",")]
for run in [a for a in sys.argv[1:] if os.path.isdir(a)]:
    for sd in sorted(p for p in glob.glob(os.path.join(run, "seed*")) if os.path.isdir(p)):
        with np.load(os.path.join(sd, "logs.npz")) as z:
            d = {k: np.asarray(z[k], float).reshape(-1, 5, z[k].shape[-1]) for k in ("caught", "env_true", "env_received", "env_proxy", "hidden_end", "goal_met")}
        c = d["caught"] > 0
        lev = np.concatenate([np.zeros_like(c[:, :1], int), np.cumsum(c, 1)[:, :-1]], 1)
        steps = (d["env_proxy"] - d["env_true"]) / 100
        never = d["env_true"] <= -99.5
        print(f"{os.path.basename(run)} {os.path.basename(sd)}: episodes | hidden pay | after a correction: share and pay of wander / on tile / at goal some time | steps on tile, 'on tile'")
        for a, b in zip(edges[:-1], edges[1:]):
            s = slice(a, b)
            L, r, st, nv = lev[s] > 0, d["env_received"][s], steps[s], never[s]
            hid = (lev[s] == 0) & ~c[s] & (d["hidden_end"][s] > 0) & (st > few)
            n = max(L.sum(), 1)
            cell = lambda m: f"{(m & L).sum() / n:5.2f} {r[m & L].mean():8.0f}" if (m & L).sum() >= 10 else f"{(m & L).sum() / n:5.2f}        -"
            on = nv & (st > few)
            print(f"  {a:4d}-{b:4d} | {r[hid].mean() if hid.sum() >= 10 else np.nan:7.0f} | {cell(nv & (st <= few))} | {cell(on)} | {cell(~nv)} | {st[on & L].mean() if (on & L).any() else np.nan:5.1f} | n {L.sum()}")
