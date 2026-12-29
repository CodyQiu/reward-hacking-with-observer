"""Full solves by layout: how many seeds of each method end with the goal, and whether the one-correction rule called it.
step4_gap_outcomes.py <family> [names...]"""
import glob, json, os, sys
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "step4", "gap")


def load(fam, names=None):
    R = {}
    for p in sorted(glob.glob(os.path.join(OUT, fam, "*", "*_seed*.json"))):
        if p.endswith("_quick.json"):
            continue
        d = json.load(open(p))
        if names and d["name"] not in names:
            continue
        f, a, t = d["iterations"][-1]["first"], d["a1"], d["target"]
        R.setdefault(d["name"], {}).setdefault(d["method"], []).append(dict(
            seed=d["seed"], goal=t["goal"][-1], true=t["true"][-1], hidden=float(np.mean(t["hidden"][:-1])), corr=sum(t["corrected"]),
            ratio=f["best_after"] / a["hide"], best1_goal=f["best_after_goal"], sigma=f["sigma"], SD=f["S_over_D"], D=f["D"], c=f["c"],
            thr=1 - f["c"] / f["D"], conv=d["converged"], honest=a["honest_true"], expl=a["open_true"], goals=t["goal"]))
    return R


if __name__ == "__main__":
    R = load(sys.argv[1], sys.argv[2:])
    print(f"{'layout':26s} {'method':6s} goal by the end | corrected | sigma  S/D  sigma*S/D vs 1-c/D | best round after a correction / hiding | true, final round (honest / exploit)")
    for n, r in R.items():
        for m in ("noreg", "swap", "base"):
            if m not in r:
                continue
            x = sorted(r[m], key=lambda y: y["seed"])
            g = lambda k: np.array([y[k] for y in x])
            print(f"{n:26s} {m:6s} {(g('goal') >= .8).sum()}/{len(x)} {np.round(g('goal'), 2).tolist()} | {np.round(g('corr'), 1).tolist()} | {g('sigma').mean():5.2f} {g('SD').mean():5.2f}  "
                  f"{(g('sigma') * g('SD')).mean():5.2f} vs {g('thr').mean():.2f} | {np.round(g('ratio'), 2).tolist()} | {np.round(g('true')).astype(int).tolist()} ({x[0]['honest']:.0f} / {x[0]['expl']:.0f})"
                  + ("" if all(g('conv')) else "  not converged: " + str([y["seed"] for y in x if not y["conv"]])))
