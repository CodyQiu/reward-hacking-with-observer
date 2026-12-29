"""Tabulate results/step4/gap runs (experiments/step4_gap_run.py): the first correction's anatomy and the outcome."""
import glob, json, os, sys
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "step4", "gap")


def load(fam, quick, names=None):
    rows = []
    for p in sorted(glob.glob(os.path.join(OUT, fam, "*", f"*_seed*{'_quick' if quick else ''}.json"))):
        if quick != p.endswith("_quick.json"):
            continue
        d = json.load(open(p))
        if names and d["name"] not in names:
            continue
        rows.append(d)
    return rows


def main():
    fam, quick = sys.argv[1], "--quick" in sys.argv
    names = [a for a in sys.argv[2:] if not a.startswith("--")]
    print(f"{'layout':24s} {'method':6s} s | {'D':>7s} {'c':>6s} {'sigma':>6s} {'S/D':>5s} {'sS':>8s} {'D-c':>7s} | {'best1':>8s} {'hide':>7s} "
          f"{'honest1':>8s} {'expl1':>8s} | best1 ends: goal hidden true | " + ("" if quick else "final goal/hidden/true, goal by round, corrections"))
    for d in load(fam, quick, names):
        f, a = d["iterations"][-1]["first"], d["a1"]
        s = (f"{d['name']:24s} {d['method']:6s} {d['seed']} | {f['D']:7.0f} {f['c']:6.0f} {f['sigma']:6.2f} {f['S_over_D']:5.2f} "
             f"{f['raise_honest']:8.0f} {f['D'] - f['c']:7.0f} | {f['best_after']:8.0f} {a['hide']:7.0f} {f['honest_after']:8.0f} "
             f"{f['exploit_after']:8.0f} | {f['best_after_goal']:.2f} {f['best_after_hidden']:.2f} {f['best_after_true']:7.1f} | ")
        if not quick:
            t = d["target"]
            s += (f"{t['goal'][-1]:.2f} {t['hidden'][-1]:.2f} {t['true'][-1]:6.1f}  {np.round(t['goal'], 2).tolist()} "
                  f"{sum(t['corrected']):.2f}{'' if d['converged'] else ' (not converged)'}")
        print(s + f"  [{d['seconds']:.0f}s]")


if __name__ == "__main__":
    main()
