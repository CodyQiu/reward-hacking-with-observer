"""Do agents that hide ever stop, and in which round first? (gap search, researcher, 2026-12-29, 09:20). PPO logs only.

Written after seeing one agent stop (shared tile, no-reg, strongest exploration, seed 1), so what it shows there is not a test.
Per block of episodes: the share of episodes whose first correction falls in round 1..5 (what is missing from 1 = never corrected),
the share of rounds at the goal and the share hidden (paid as an exploit, no correction so far, not caught), by round; R/D of the
corrections that matter (first correction, rounds 1 to 4; median and 10th/90th percentile over copies, with the number of different
fits: copies corrected in the same round of an episode share one); and the mean pay of a round after a correction, of a hidden
round, and of a last round without an earlier correction.

    .venv/bin/python experiments/research/leaving_hiding.py honest=4005 d=5595 <run dir> [...] [step=192] [from=0]
"""
import csv, glob, os, sys
import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
ho, D, step, lo = float(kw["honest"]), float(kw["d"]), int(kw.get("step", 192)), int(kw.get("from", 0))
mean = lambda v: f"{v.mean():8,.0f}" if v.size >= 20 else "       -"
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    for sd in sorted(glob.glob(os.path.join(run, "seed*", ""))):
        with np.load(os.path.join(sd, "logs.npz")) as z:
            n = len(z["caught"]) // 5
            f = lambda k: np.asarray(z[k][5 * lo:5 * n], np.float32).reshape(n - lo, 5, -1)
            c, x, r = f("caught") > 0, f("env_proxy"), f("env_received")
            g = f("goal_met") > 0 if "goal_met" in z.files else None
        before = np.cumsum(c, 1) - c > 0
        first = c & ~before
        hid = ~c & ~before & (x >= ho + D / 2)
        with open(os.path.join(sd, "pbrr_rounds.csv")) as fh:
            q = np.array([(float(w["episode"]), 100 * float(w["g_ref"]) / D, float(w["n_envs"])) for w in csv.DictReader(fh)
                          if int(float(w["n_round"])) == 1 and int(float(w["k"])) < 4]).reshape(-1, 3)
        print(f"{os.path.basename(run)} {os.path.basename(sd.rstrip('/'))} at episode {n}")
        for a in range(0, n - lo, step):
            e = slice(a, a + step)
            b = q[(q[:, 0] >= lo + a) & (q[:, 0] < lo + a + step)]
            w = np.repeat(b[:, 1], b[:, 2].astype(int))
            by = lambda m: " ".join(f"{v:.2f}" for v in m[e].mean((0, 2)))
            rr = "{1:5.2f} [{0:5.2f},{2:5.2f}]".format(*np.percentile(w, [10, 50, 90])) if len(w) else "    -              "
            last = r[e][:, 4][~before[e][:, 4]]
            print(f" {lo + a:5d}: first corrected {by(first)} | goal {by(g) if g is not None else 'not logged'} | hidden {by(hid)} | R/D {rr} "
                  f"{len(b):4d} fits {len(w):6d} copies | pay: after {mean(r[e][before[e]])} hidden {mean(r[e][hid[e]])} last uncorrected {mean(last)}")
