"""Does an agent reach the grid's goal square, but later than the round's deadline of 30 steps? (gap search, researcher, 2026-12-29).
PPO logs only. The true reward pays +50 on entering the goal square and -1 on every other step before it, so a copy's true round return t
gives its arrival step: 50 - t (honest play: 28). Copies that never arrive have t = -100. Rounds after a first correction only.

    .venv/bin/python experiments/research/late_goal.py <run dir> [...] [step=24]
"""
import glob, os, sys
import numpy as np
step = next((int(a[5:]) for a in sys.argv[1:] if a.startswith("step=")), 24)
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    for p in sorted(glob.glob(os.path.join(run, "seed*", "logs.npz"))):
        with np.load(p) as z:
            t, g, k, rec, hon = (np.asarray(z[q], np.float32).reshape(-1, 5, z[q].shape[-1]) for q in ("env_true", "goal_met", "caught", "env_received", "hidden_end"))
        after = np.cumsum(k, 1) - k > 0
        print(f"{os.path.basename(run)} {p.split('/')[-2]} at episode {len(t)}")
        for a in range(0, len(t), step):
            q = after[a:a + step]; T, G, R = t[a:a + step][q], g[a:a + step][q] > 0, rec[a:a + step][q]
            if not len(T):
                continue
            arr = T > -99.5; late = arr & ~G; s = 50 - T
            pct = np.percentile(s[late], [10, 50, 90]).round(0) if late.any() else "-"
            med = lambda m: f"{np.median(R[m]):,.0f}" if m.sum() >= 5 else "-"
            print(f"   {a:4d}: goal {G.mean():.2f} | arrives too late {late.mean():.2f} (step 10/50/90%: {pct}) | never {1 - arr.mean():.2f} | received: goal {med(G)}, late {med(late)}, never {med(~arr)}")
