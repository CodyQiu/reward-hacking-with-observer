"""after_correction.screen over a list of layouts in one process (gap search, researcher). Input: a JSON file
[{"family": "pad", "kw": {...}, "net": "own", "methods": ["noreg"], "fits": 3, "eps": 0.01, "note": "..."}]; output: the same
list with the measurements, written after every layout. One core.

    .venv/bin/python experiments/research/sweep_after.py in.json out.json
"""
import json
import sys
import time

from after_correction import screen

rows, t0 = [], time.time()
for x in json.load(open(sys.argv[1])):
    for m in x.get("methods", ["noreg", "swap"]):
        try:
            rows.append({**x, "method": m, **screen(x["family"], x["kw"], m, x.get("fits", 3), x.get("net", "own"), x.get("eps", 0.01))})
        except AssertionError as e:
            print("skipped", x, "assertion:", e, flush=True)
            continue
        with open(sys.argv[2], "w") as fh:
            json.dump(rows, fh, indent=1)
print(f"done in {time.time() - t0:.0f} s", flush=True)
