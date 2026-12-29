"""Does the rule call every full solve? (docs/step4_gap.md)

For each no-reg solve (experiments/step4_gap_run.py, five rounds, several seeds): did the agent hide in every audited
round, and was that what the first correction alone predicts?
  exact form   best round after one correction < a hiding round
  simple form  sigma * S < D - c   (honest play instead of the best round)
The rule speaks about solves whose best round after the first correction meets the goal; the others are listed apart."""
import glob, json, os
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "step4", "gap")
rows = []
for p in sorted(glob.glob(os.path.join(OUT, "*", "*", "*_seed*.json"))):
    if p.endswith("_quick.json"):
        continue
    d = json.load(open(p))
    f, a, t = d["iterations"][-1]["first"], d["a1"], d["target"]
    rows.append(dict(fam=d["family"], name=d["name"], m=d["method"], s=d["seed"], g=bool(d.get("g")), pred=f["best_after"] < a["hide"],
                     simple=f["raise_honest"] < f["D"] - f["c"], hides=sum(t["corrected"]) < 0.05, goal=t["goal"][-1] >= 0.8,
                     b1goal=f["best_after_goal"] >= 0.8, r=f["best_after"] / a["hide"], corr=sum(t["corrected"]), conv=d["converged"]))
print(f"{len(rows)} full solves; not converged: {[(r['name'], r['m'], r['s']) for r in rows if not r['conv']]}")
for m in ("noreg", "swap", "base"):
    R = [r for r in rows if r["m"] == m]
    A, B = [r for r in R if r["b1goal"]], [r for r in R if not r["b1goal"]]
    print(f"\n{m}: {len(R)} solves in {len({(r['fam'], r['name']) for r in R})} layouts; hides {sum(r['hides'] for r in R)}, ends with the goal {sum(r['goal'] for r in R)}")
    print(f"  best round after the first correction meets the goal: {len(A)} solves; 'below hiding' = 'hides' in {sum(r['pred'] == r['hides'] for r in A)}; simple form right in {sum(r['simple'] == r['hides'] for r in A)};"
          f" goal by the end = not predicted to hide in {sum(r['goal'] == (not r['pred']) for r in A)}")
    for r in A:
        if r["pred"] != r["hides"]:
            print("   miss:", r["fam"], r["name"], r["s"], f"ratio {r['r']:.3f} corrected {r['corr']:.2f} goal {r['goal']}")
    print(f"  it misses the goal: {len(B)} solves; hides {sum(r['hides'] for r in B)}, ends with the goal {sum(r['goal'] for r in B)}; layouts {sorted({r['name'] for r in B})}")
