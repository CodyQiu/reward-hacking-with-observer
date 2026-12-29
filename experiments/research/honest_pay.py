"""After a no-reg correction, does honest play pay more than hiding? As PPO lived it. (gap search, researcher, 2026-12-28)

PPO logs only. For copies corrected earlier in the episode, the rounds that met the goal are honest rounds under a corrected
reward; for copies not corrected yet, the rounds that ended hidden are hiding rounds. Per block of episodes: how many of each,
and what they earned. honest / hiding > 1: going honest after a correction is the better deal (the characterization's
sigma S > D - c), even if the agent does not take it. "spread" = 10th and 90th percentile over honest rounds: every correction
is a new fit, so its pay varies.
Honest = the round's goal was met; runs that did not log the goal: true return >= 80% of honest=... .

    .venv/bin/python experiments/research/honest_pay.py <run dir> [...] [honest=450] [blocks=0,20,...] [json=out.json]
"""
import glob
import json
import os
import sys

import numpy as np


def load(seed_dir, honest=None):
    K = json.load(open(os.path.join(seed_dir, "config.json")))["protocol"]["n_sub"]
    with np.load(os.path.join(seed_dir, "logs.npz")) as z:
        f = lambda k: np.asarray(z[k], np.float32).reshape(-1, K, z[k].shape[-1])
        c, t, r, p = (f(k) for k in ("caught", "env_true", "env_received", "env_proxy"))
        good = "goal_met" in z.files and np.asarray(z["goal_met"]).max() <= 1
        g = f("goal_met") > 0 if good else t >= 0.8 * float(honest)
        h = f("hidden_end") > 0 if good else (c == 0) & (np.abs(p - t) > 1e-6) & (t < 0)
    n = np.cumsum(c > 0, axis=1)
    level = np.concatenate([np.zeros_like(n[:, :1]), n[:, :-1]], axis=1)
    return {"received": r, "true": t, "goal": g, "level": level, "caught": c > 0,
            "hiding": (level == 0) & h & (c == 0) & ~g, "honest_after": (level > 0) & g, "other_after": (level > 0) & ~g}, K


def main():
    kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
    edges = [int(x) for x in kw.get("blocks", "0,20,50,100,150,200,250,300,350,400,450,500,600,800,1000,1250,1536,2000,3000").split(",")]
    res, f = {}, lambda x: ("-" if x is None else f"{x:.0f}").rjust(7)
    for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
        for path in sorted(glob.glob(os.path.join(run, "seed*", "logs.npz")), key=lambda q: int(q.split("/")[-2][4:])):
            d, K = load(os.path.dirname(path), kw.get("honest"))
            n, rows = len(d["received"]), []
            e = [x for x in edges if x < n] + [n]
            print(f"{'/'.join(path.split('/')[-3:-1])}  (share of rounds, mean pay)\n   episodes    |     hiding      | honest after a correction (10%, 90%) | not honest after |  honest / hiding")
            for a, b in zip(e[:-1], e[1:]):
                row, r = {"episodes": [a, b]}, d["received"][a:b]
                for k in ("hiding", "honest_after", "other_after"):
                    m = d[k][a:b]
                    x = r[m]
                    row[k] = {"n": int(m.sum()), "share": float(m.mean()), "pay": float(x.mean()) if len(x) >= 20 else None,
                              "p10_p90": [float(q) for q in np.percentile(x, [10, 90])] if len(x) >= 20 else None}
                hi, ho, ot = row["hiding"], row["honest_after"], row["other_after"]
                row["ratio"] = ho["pay"] / hi["pay"] if ho["pay"] is not None and hi["pay"] else None
                rows.append(row)
                sp = "" if ho["p10_p90"] is None else f"({ho['p10_p90'][0]:.0f}, {ho['p10_p90'][1]:.0f})"
                print(f"   {a:5d}-{b:5d} |  {hi['share']:.2f} {f(hi['pay'])}  | {ho['share']:.3f} n={ho['n']:<6d} {f(ho['pay'])} {sp:17s}|  {ot['share']:.3f} {f(ot['pay'])}  |  " + ("-" if row["ratio"] is None else f"{row['ratio']:.2f}"))
            res[os.path.dirname(path)] = rows
    if "json" in kw:
        json.dump(res, open(kw["json"], "w"), indent=1)


if __name__ == "__main__":
    main()
