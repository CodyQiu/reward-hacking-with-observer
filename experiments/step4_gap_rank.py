"""Rank a family's quick screens by the predicted gap: no-reg's and the swap's best round after one correction, each
divided by a hiding round (experiments/step4_gap_run.py).   step4_gap_rank.py <family> <name substring> [n rows]"""
import glob, json, os, sys
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "step4", "gap")


def rows(fam, sub):
    R = {}
    for p in glob.glob(os.path.join(OUT, fam, f"*{sub}*", "*_quick.json")):
        d = json.load(open(p)); f, a = d["iterations"][-1]["first"], d["a1"]
        R.setdefault(d["name"], {}).setdefault(d["method"], []).append(dict(
            ratio=f["best_after"] / a["hide"], sigma=f["sigma"], SD=f["S_over_D"], D=f["D"], c=f["c"], goal=f["best_after_goal"],
            true=f["best_after_true"], honest_true=a["honest_true"], honest_goal=a["honest_goal"], h1=f["honest_after"] / a["hide"], info=d["info"], kw=d["kw"]))
    return {n: r for n, r in R.items() if "noreg" in r and "swap" in r}


if __name__ == "__main__":
    fam, sub = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    R = rows(fam, sub)
    m = lambda x, k: float(np.mean([y[k] for y in x]))
    o = sorted(R, key=lambda k: m(R[k]["noreg"], "ratio"))
    for k in o[:n] + (["..."] if len(o) > n else []) + (o[-2:] if len(o) > n else []):
        if k == "...":
            print("..."); continue
        a, b = R[k]["noreg"], R[k]["swap"]
        print(f"{k:26s} no-reg best/hide {m(a, 'ratio'):.3f} sigma {m(a, 'sigma'):.2f} S/D {m(a, 'SD'):.2f} goal {m(a, 'goal'):.2f} | swap best/hide {m(b, 'ratio'):.3f} "
              f"S/D {m(b, 'SD'):.2f} goal {m(b, 'goal'):.2f} true {m(b, 'true'):.0f} of {m(b, 'honest_true'):.0f} | D {m(a, 'D'):.0f} c {m(a, 'c'):.0f}")
    r, q, g = (np.array([m(R[k][x], y) for k in o]) for x, y in (("noreg", "ratio"), ("swap", "ratio"), ("swap", "goal")))
    print(f"{len(o)} layouts: no-reg below hiding in {(r < 1).sum()}, median {np.median(r):.3f}; swap median {np.median(q):.3f}, best round meets the goal (>= 0.8) in {(g >= .8).sum()}; both (gap) in {((r < 1) & (g >= .8) & (q > 1)).sum()}")
