"""Early in training, does an agent hide because it can't yet collect what a correction pays? (gap search, researcher, 2026-12-30, 06:20).
PPO logs only. Written after seeing two no-reg agents on the shared tile with 10 charging steps hide between episodes 10 and 170 and
then stop, although corrections paid honest play more than the exploit's lead all along; so what it shows there is not a test.

Per block of episodes, over rounds 2 to 4: "hides" = share of rounds that end hidden, paid at least half of the exploit's lead, with no
correction so far; "after" = mean received return of a round after a correction, what being corrected REALLY pays the agent;
"hidden" = mean received return of a hidden round; "honest" = what honest play earns under the same corrections (its own return plus
100 x g_ref, first corrections, median over copies); "can" = the share of rounds after a correction that reach the goal.

    .venv/bin/python experiments/research/early_hiding.py honest=1035 d=8565 <run dir> [...] [step=10] [to=200]
"""
import glob, os, subprocess, sys
import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
ho, D, step, to = float(kw["honest"]), float(kw["d"]), int(kw.get("step", 10)), int(kw.get("to", 200))
mean = lambda v: f"{v.mean():8,.0f}" if v.size >= 20 else "       -"
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    for sd in sorted(glob.glob(os.path.join(run, "seed*", ""))):
        with np.load(os.path.join(sd, "logs.npz")) as z:
            n = min(len(z["caught"]) // 5, to)
            f = lambda k: np.asarray(z[k][:5 * n], np.float32).reshape(n, 5, -1)
            c, x, r, g, h = f("caught") > 0, f("env_proxy"), f("env_received"), f("goal_met") > 0, f("hidden_end") > 0
        before = np.cumsum(c, 1) - c > 0
        hid = h & ~before & ~c & (x >= ho + D / 2)
        awk = f"NR>1 {{ if ($2>={n}) exit; if ($4==1) print $2, $15, $5 }}"
        q = np.array([l.split() for l in subprocess.run(["awk", "-F,", awk, sd + "/pbrr_rounds.csv"], capture_output=True, text=True).stdout.splitlines()], float).reshape(-1, 3)
        print(f"{os.path.relpath(sd, os.path.dirname(run))}\n   episodes  hides    after   hidden   honest   can")
        for a in range(0, n - step + 1, step):
            w = slice(a, a + step)
            b, H, m = before[w, 1:4], hid[w, 1:4], q[(q[:, 0] >= a) & (q[:, 0] < a + step)]
            o = np.argsort(m[:, 1])
            R = 100 * m[o][np.searchsorted(np.cumsum(m[o][:, 2]), m[:, 2].sum() / 2), 1] if len(m) else np.nan
            print(f"  {a:4d}-{a + step:4d}  {H.mean():5.2f} {mean(r[w, 1:4][b])} {mean(r[w, 1:4][H])} {ho + R:8,.0f}  {g[w, 1:4][b].mean() if b.sum() >= 20 else np.nan:4.2f}")
