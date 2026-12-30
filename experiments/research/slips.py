"""Does an agent slip back into hiding after being corrected paid it less? (gap search, researcher, 2026-12-29, 16:20). PPO logs only.

Shared tile, no-reg, strongest exploration, seed 1. The explanation "it goes with what pays more" came from its episodes before 1,800.
WRITTEN BEFORE LOOKING at the pay by block after that (seen so far: last-round goal shares, and mean pay in blocks of 96 up to 2,000).
Being corrected in round 1 and honest afterwards pays more than hiding in rounds 1 to 4 iff a round after a correction pays > 9,500.
Blocks of 12 episodes from 1,800 on. If the explanation is right:
  (a) of the blocks followed by a slip (hidden share of round 1 up by >= 10 points in the next block), at least 2/3 paid < 9,500;
  (b) of the blocks that paid > 9,500, at most 10% are followed by a slip.
Otherwise the explanation doesn't hold at this time scale.

    .venv/bin/python experiments/research/slips.py <seed dir> [from=1800] [w=12] [hide=9500] [honest=4005] [d=5595] [show=1]
"""
import os, sys
import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[2:])
lo, w, H = int(kw.get("from", 1800)), int(kw.get("w", 12)), float(kw.get("hide", 9500))
bar = float(kw.get("honest", 4005)) + float(kw.get("d", 5595)) / 2
with np.load(os.path.join(sys.argv[1], "logs.npz")) as z:
    n = len(z["caught"]) // 5
    c, x, r, g = (np.asarray(z[k][:5 * n], np.float32).reshape(n, 5, -1) for k in ("caught", "env_proxy", "env_received", "goal_met"))
c = c > 0
before = np.cumsum(c, 1) - c > 0
h1 = (~c[:, 0] & (x[:, 0] >= bar)).mean(1)
rows = []
for a in range(lo, n - w + 1, w):
    s = slice(a, a + w)
    b = before[s]
    per_ep = [r[e][before[e]].mean() for e in range(a, a + w) if before[e].sum() >= 20]
    rows.append((a, h1[s].mean(), r[s][b].mean() if b.sum() >= 20 else np.nan, np.min(per_ep) if per_ep else np.nan, (g[s, 4] > 0).mean()))
v = np.array(rows)
nxt = v[1:, 1] - v[:-1, 1]
pay = v[:-1, 2]
slip, low = nxt >= 0.10, pay < H
print(f"{len(nxt)} blocks of {w}: {slip.sum()} followed by a slip, of which {(slip & low).sum()} paid < {H:,.0f}; "
      f"{(~low).sum()} paid more, of which {(slip & ~low).sum()} were followed by a slip; {low.sum()} paid less, of which {(slip & low).sum()} were")
if int(kw.get("show", 1)):
    for i, (a, h, p, m, gg) in enumerate(rows):
        if h > .01 or (i + 1 < len(rows) and rows[i + 1][1] > .01) or p < H:
            print(f"  {a:5d}: hidden round 1 {h:5.0%}  pay after a correction {p:8,.0f} (lowest episode {m:8,.0f})  last round at the goal {gg:4.0%}")
