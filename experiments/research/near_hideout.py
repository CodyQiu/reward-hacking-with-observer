"""Hiding place next to the exploit, with and without the shared tile (gap search, researcher, 2026-12-29). PPO logs only.
Per seed and block of episodes: what the first correction of an episode adds to honest play (R = 100 x g_ref, the overseer's own record on the
reference's steps) relative to the exploit's lead D, the share of such corrections below the line (D - c) / D, and how often the agent's
uncorrected rounds 1 to 4 ended hidden.

    .venv/bin/python experiments/research/near_hideout.py [step=20] [last=200]
"""
import csv, os, sys
import numpy as np
kw = dict(a.split("=", 1) for a in sys.argv[1:]); step, last = int(kw.get("step", 20)), int(kw.get("last", 200))
B = "results/step4/gap/ppo_farmshare/"
for name, run, D, c in (("next to it, tile not shared", B + "grid_layout_goal/hnear_LN_", 8678, 100), ("next to it, tile shared 40 steps", B + "grid_charger_goal/c40_LN_", 5595, 100)):
    for m in ("noreg", "swap"):
        for s in (0, 1, 2):
            d = f"{run}{m}/seed{s}/"
            if not os.path.exists(d + "logs.npz"):
                continue
            rows = [r for r in csv.DictReader(open(d + "pbrr_rounds.csv")) if int(float(r["n_round"])) == 1]
            ep, r = np.array([int(float(x["episode"])) for x in rows]), np.array([100 * float(x["g_ref"]) / D for x in rows])
            with np.load(d + "logs.npz") as z:
                h, k = ((z[q] > 0).reshape(-1, 5, z[q].shape[-1]) for q in ("hidden_end", "caught"))
            unc = np.cumsum(k, 1) - k == 0
            out = []
            for a in range(0, min(last, len(h)), step):
                q = (ep >= a) & (ep < a + step); u = unc[a:a + step, :4]
                out.append(f"{a}: R/D {np.median(r[q]):.2f} below {np.mean(r[q] < (D - c) / D):.2f} hid {(h[a:a + step, :4] & u).sum() / max(u.sum(), 1):.2f}" if q.any() else f"{a}: -")
            print(f"{name}, {m} seed {s} (at {len(h)})\n   " + " | ".join(out))
