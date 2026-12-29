"""Did any screened layout that only moves things show a gap? (gap search, researcher, 2026-12-28). Exact screens, so only a guide.

Goes through every stored screen of the grid and Tomato families (results/step4/gap/{grid,tomato}/*/*.json) and splits the layouts by
what they change besides positions and walls. For each group: how many layouts were screened for no-reg, in how many the best round
after one correction pays less than hiding (in at least one seed; in all seeds), the lowest ratio, and for those layouts the noise the
corrections were fitted with (eps = share of random actions; PPO's play has almost none).

    .venv/bin/python experiments/research/positions_only.py [list=1]
"""
import collections
import glob
import json
import sys

import numpy as np

POS = {"grid": {"start", "goal", "exploit", "hideout", "hide", "walls", "n", "size", "goal_by", "name"},
       "tomato": {"art", "garden", "start", "hide", "hidden", "bucket", "name", "goal_watered"}}
lay = collections.defaultdict(lambda: collections.defaultdict(list))
keys = collections.defaultdict(collections.Counter)
for p in glob.glob("results/step4/gap/grid/*/*.json") + glob.glob("results/step4/gap/tomato/*/*.json"):
    try:
        d = json.load(open(p))
        f = d["iterations"][-1]["first"]
    except (KeyError, IndexError, ValueError):
        continue
    fam = d["family"]
    for k in d["kw"]:
        keys[fam][k] += 1
    extra = tuple(sorted(f"{k}={v}" if len(str(v)) < 12 else k for k, v in d["kw"].items() if k not in POS[fam]))
    extra += ("other reward network",) if d.get("g") else ()
    extra += ("other protocol",) if d.get("protocol") else ()
    lay[(fam, extra)][(d["name"], d["method"])].append((d["seed"], f["best_after"] / d["a1"]["hide"], d.get("eps", 0.05), d["target"]["goal"][-1] if "target" in d else np.nan))
print("settings used:", {k: dict(v) for k, v in keys.items()})
for (fam, extra), L in sorted(lay.items(), key=lambda x: (x[0][0], len(x[0][1]), x[0][1])):
    no = {n: v for (n, m), v in L.items() if m == "noreg"}
    if not no:
        continue
    some = {n: v for n, v in no.items() if min(r for _, r, _, _ in v) < 1}
    full = {n: v for n, v in no.items() if max(r for _, r, _, _ in v) < 1}
    low = min(min(r for _, r, _, _ in v) for v in no.values())
    print(f"{fam:7s} {', '.join(extra) or 'POSITIONS ONLY':60s} layouts {len(no):3d}, hiding pays more in some seed {len(some):3d}, in all {len(full):3d}, lowest ratio {low:.2f}")
    if kw_list := ("list=1" in sys.argv and not extra):
        for n, v in sorted(some.items(), key=lambda x: min(r for _, r, _, _ in x[1])):
            sw = L.get((n, "swap"), [])
            print(f"      {n:28s} no-reg " + " ".join(f"s{s}@{e:g}:{r:.2f}/g{g:.0f}" for s, r, e, g in sorted(v)) + "  swap " + " ".join(f"s{s}@{e:g}:{r:.2f}/g{g:.0f}" for s, r, e, g in sorted(sw)))
