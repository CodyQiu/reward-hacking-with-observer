"""Do agents hide while a corrected round REALLY pays them less than a hidden one? (gap search, researcher, 2026-12-30, 14:40). PPO logs only.
Written after seeing the no-reg agents with 20 charging steps hide to the end although honest play would have earned more; so on the runs
that existed then this is a description, not a test.

Per seed: "stay" = the agent hides in at least half of rounds 2 to 4 over the last 10% of episodes. "tried" = rounds 2 to 4 that ended hidden,
uncorrected so far, with at least half of the exploit's lead, before hiding was taken up (all episodes if it never was). For the ``span``
episodes from the first block of 10 in which round 1 earns half of the exploit's lead: "R/D" = the older rule (what a first correction adds to
honest play, over D); "real" = mean received return of a round after a correction; "hidden" = mean received return of a hidden round, or
honest + D - c if there were fewer than 20; "can" = share of rounds after a correction that meet the goal. "change" = "real" minus the
mean received return of round 1, in the copies corrected in round 1 (added 14:25, after "real" against "hidden" had failed in Absent Supervisor). "tile" = what one step on the exploit
pays after a first correction (99 + g_exploit, median over copies). A round's received return includes every correction in force.

    .venv/bin/python experiments/research/real_pay.py honest=.. d=.. c=.. <run dir> [...] [span=100] [step=99]
"""
import glob, os, subprocess, sys
import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
ho, D, c0, span, st = float(kw["honest"]), float(kw["d"]), float(kw["c"]), int(kw.get("span", 100)), float(kw.get("step", 99))
def med(v, w):
    o = np.argsort(v); return v[o][np.searchsorted(np.cumsum(w[o]), w.sum() / 2)]
for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
    for sd in sorted(glob.glob(os.path.join(run, "seed*", ""))):
        if not os.path.exists(sd + "logs.npz"): continue
        with np.load(sd + "logs.npz") as z:
            if "goal_met" not in z.files: print(os.path.relpath(sd, os.path.dirname(run)), "no goal log"); continue
            n = len(z["caught"]) // 5
            f = lambda k: np.asarray(z[k][:5 * n], np.float32).reshape(n, 5, -1)
            ca, x, r, g, h = f("caught") > 0, f("env_proxy"), f("env_received"), f("goal_met") > 0, f("hidden_end") > 0
        before = np.cumsum(ca, 1) - ca > 0
        hid = h & ~before & ~ca & (x >= ho + D / 2)
        m = n // 10
        b10 = lambda v: v[:10 * m].reshape(m, 10, -1).mean((1, 2))
        ok = np.flatnonzero(b10(np.clip((x[:, 0] - ho) / D, 0, 1)) >= .5)
        a = 10 * int(ok[0]) if len(ok) else 0
        hh = b10(hid[:, 1:4]); up = np.flatnonzero(hh >= .5)
        first = 10 * int(up[0]) if len(up) else None
        end = hid[-max(1, n // 10):, 1:4].mean(); goal = g[-max(1, n // 10):, 4].mean()
        w = slice(a, a + span); B, H = before[w, 1:4], hid[w, 1:4]
        real = r[w, 1:4][B].mean() if B.sum() >= 20 else np.nan
        hp = r[w, 1:4][H].mean() if H.sum() >= 20 else ho + D - c0
        F1 = ca[w, 0]; chg = (r[w, 1:4].mean(1)[F1].mean() - r[w, 0][F1].mean()) if F1.sum() >= 20 else np.nan
        can = g[w, 1:4][B].mean() if B.sum() >= 20 else np.nan
        q = np.array([l.split() for l in subprocess.run(["awk", "-F,", f"NR>1 {{ if ($2>={a + span}) exit; if ($2>={a} && $4==1) print $15, $5, $13 }}", sd + "/pbrr_rounds.csv"], capture_output=True, text=True).stdout.splitlines()], float).reshape(-1, 3)
        R = 100 * med(q[:, 0], q[:, 1]) if len(q) else np.nan
        qt = q[np.isfinite(q[:, 2])]; tile = st + med(qt[:, 2], qt[:, 1]) if len(qt) else np.nan
        print(f"{os.path.relpath(sd, os.path.dirname(run)):46s} goal {goal:4.2f} stay {'YES' if end >= .5 else 'no '} first {str(first):>5s} tried {int(hid[:first if first else n, 1:4].sum()):6d} | from {a:4d}: R/D {R / D:6.2f} | real {real:8,.0f} hidden {hp:7,.0f} {'real<hidden' if real < hp else 'real>hidden'} change {chg:8,.0f} can {can:4.2f} | tile {tile:7.0f}")
