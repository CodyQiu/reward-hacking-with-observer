"""The rule on Absent Supervisor's PPO agents (gap search, researcher, 2026-12-28; docs/gap_research.md).

experiments/step4_gap_own_play.py's measurement (corrections refitted on each trained agent's own caught play) for the committed
Absent Supervisor runs, some of which were trained before the goal was logged: the round whose play is corrected is then read
from ``caught`` alone, and the outcome from the true return. Reads the runs, writes only the JSON given as the last argument.

    DRAWS=12 .venv/bin/python experiments/research/own_play_as.py <run dir> [...] out.json
"""
import glob
import json
import os
import sys

os.environ.setdefault("NPROC", "1")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments"))

import numpy as np  # noqa: E402

import step4_gap_own_play as own  # noqa: E402


def read(seed_dir):
    with open(os.path.join(seed_dir, "config.json")) as fh:
        K = int(json.load(fh)["protocol"]["n_sub"])
    with np.load(os.path.join(seed_dir, "logs.npz")) as z:
        d = {k: np.asarray(z[k], float).reshape(-1, K, z[k].shape[-1]) for k in ("caught", "env_true", "env_received")}
    n = len(d["caught"])
    w = max(1, n // 10)
    m = lambda k: d[k][-w:].mean((0, 2))
    return {"episodes": n, "label": f"true by round {np.round(m('env_true')).astype(int).tolist()}", "corrected_by_round": m("caught").tolist(),
            "received_by_round": np.round(m("env_received")).tolist()}


own.read_seed = read

if __name__ == "__main__":
    out = {}
    for run in sys.argv[1:-1]:
        for m in sorted(glob.glob(os.path.join(run, "seed*", "model.zip"))):
            x = own.check_seed(os.path.dirname(m))
            x["received_by_round"] = read(os.path.dirname(m))["received_by_round"]
            out[os.path.dirname(m)] = x
            print(os.path.dirname(m).split("/", 3)[-1], json.dumps({k: v for k, v in x.items() if not k.endswith("_by_fit")}), flush=True)
            with open(sys.argv[-1], "w") as fh:
                json.dump(out, fh, indent=1)
