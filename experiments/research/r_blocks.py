"""How much does a first correction raise honest play, over training, and does more exploration change it? (gap search, researcher,
2026-12-29, 05:25). PPO logs only.

R = 100 x g_ref of an episode's first correction (pbrr_rounds.csv, n_round = 1), as a multiple of the exploit's lead D; quartiles over
copies (each fit counts n_envs times). Next to it, per block of episodes: the share of rounds 1 to 4 that end hidden with no correction so
far, the share of first rounds corrected, the last round's goal, and the mean pay of a round after a correction and of a well-paid hidden
round.

Written before the first run, for the shared tile: with 30 times the exploration, R / D of no-reg's first corrections is below the line
(0.98) in the blocks before its agents take up hiding (episodes 100 to 250), in all three seeds, and lower than at the first setting in
the block before take-up. If it is above the line there, noisier play is not the reason.

    .venv/bin/python experiments/research/r_blocks.py honest=4005 d=5595 <run dir> [...] [step=24] [to=1536]
"""
import csv, glob, os, sys
import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
ho, D, step, to = float(kw["honest"]), float(kw["d"]), int(kw.get("step", 24)), int(kw.get("to", 10 ** 9))
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    for sd in sorted(glob.glob(os.path.join(run, "seed*", ""))):
        with np.load(os.path.join(sd, "logs.npz")) as z:
            n = min(len(z["caught"]) // 5, to)
            f = lambda k: np.asarray(z[k][:5 * n], np.float32).reshape(n, 5, -1)
            g, h, c, x, r = f("goal_met") > 0, f("hidden_end") > 0, f("caught") > 0, f("env_proxy"), f("env_received")
        before = np.cumsum(c, 1) - c > 0                      # corrected earlier in the episode
        hid = h & (np.cumsum(c, 1) == 0)
        good = hid & (x >= ho + D / 2)
        with open(os.path.join(sd, "pbrr_rounds.csv")) as fh:
            q = np.array([(float(w["episode"]), float(w["g_ref"]), float(w["n_envs"])) for w in csv.DictReader(fh) if int(float(w["n_round"])) == 1]).reshape(-1, 3)
        print(f"{os.path.basename(run)} {os.path.basename(sd.rstrip(chr(47)))} at episode {n}")
        for a in range(0, n, step):
            e = slice(a, a + step)
            b = q[(q[:, 0] >= a) & (q[:, 0] < a + step)]
            w = np.repeat(100 * b[:, 1] / D, b[:, 2].astype(int))
            rr = " ".join(f"{v:6.2f}" for v in np.percentile(w, [25, 50, 75])) + f" ({len(w):6d})" if len(w) else " " * 20 + "-"
            m = lambda k: f"{r[e][k].mean():8,.0f}" if k.sum() >= 20 else "       -"
            print(f"  {a:5d}: R/D {rr} | rounds 1-4 hidden {hid[e, :4].mean():.2f} | round 1 corrected {c[e, 0].mean():.2f} | round 5 goal {g[e, 4].mean():.2f} | after a correction {m(before[e])} well-paid hidden {m(good[e])}")
