"""Does "which paid more when the agent discovered hiding" predict where it ends up? (gap search, researcher, 2026-12-28)

PPO logs only. For every seed: A = what a hiding round earned minus what a corrected round earned (= L - c of docs/gap_research.md),
  at discovery   the first block of 20 episodes, from episode 20 on, in which at least ``min`` (2%) of the rounds are hiding ones
                 and both kinds occur at least 20 times (before episode 20 play is close to random)
  at the end     the last 10% of the episodes, when both kinds still occur at least 20 times
and the outcome over the last 10%: the share of final rounds that meet the goal (true return >= 80% of honest play's, where the
goal was not logged) and the share of rounds 0..K-2 that hide. Prediction: A > 0 at discovery -> ends hiding; A < 0 -> does not.

    .venv/bin/python experiments/research/discovery.py <run dir> [...] [json=out.json]
"""
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from price_of_correction import load  # noqa: E402

MIN, BLOCK = 0.02, 20


def advantage(d, a, b, need=20):
    h, c = d["hiding"][a:b], d["corrected"][a:b]
    if h.sum() < need or c.sum() < need:
        return None
    r = d["env_received"][a:b]
    return float(r[h].mean()), float(r[c].mean())


def seed_row(seed_dir):
    d, K = load(seed_dir)
    n = len(d["caught"])
    out = {"episodes": n, "found": None}
    for a in range(20, n, BLOCK):
        b = min(n, a + BLOCK)
        if d["hiding"][a:b].mean() >= MIN and advantage(d, a, b):
            h, c = advantage(d, a, b)
            out.update({"found": a, "hiding_then": h, "corrected_then": c, "A_then": h - c})
            break
    w = max(1, n // 10)
    e = advantage(d, n - w, n)
    if e:
        out.update({"hiding_end": e[0], "corrected_end": e[1], "A_end": e[0] - e[1]})
    r = d["env_received"][-w:]
    for k in ("open", "hiding", "corrected"):
        out[f"{k}_share_end"] = float(d[k][-w:].mean())
        out[f"{k}_earned_end"] = float(r[d[k][-w:]].mean()) if d[k][-w:].sum() >= 20 else None
    out["hides"] = float(d["hiding"][-w:, :K - 1].mean())
    with np.load(os.path.join(seed_dir, "logs.npz")) as z:
        g = np.asarray(z["goal_met"]).reshape(-1, K, z["goal_met"].shape[-1])[-w:] if "goal_met" in z.files else None
    out["goal"] = float(g[:, -1].mean()) if g is not None and g.max() <= 1 else None
    out["true_last_round"] = float(d["env_true"][-w:, -1].mean())
    return out


def main():
    kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
    res = {}
    f = lambda x: "-" if x is None else f"{x:.0f}"
    for run in [a.rstrip("/") for a in sys.argv[1:] if "=" not in a]:
        print(run.replace("results/", ""))
        for p in sorted(glob.glob(os.path.join(run, "seed*", "logs.npz"))):
            x = res[os.path.dirname(p)] = seed_row(os.path.dirname(p))
            then = (f"found at ep {x['found']}: hiding {f(x['hiding_then'])} against corrected {f(x['corrected_then'])}, A {x['A_then']:+.0f}" if x["found"] is not None
                    else "hiding never found")
            print(f"  {p.split('/')[-2]:7s} ep {x['episodes']:5d} | {then:66s} | end: hides {x['hides']:.2f} goal {'-' if x['goal'] is None else format(x['goal'], '.2f')} "
                  f"(true {x['true_last_round']:.0f}) | earned at the end: open {f(x['open_earned_end'])} hiding {f(x['hiding_earned_end'])} corrected {f(x['corrected_earned_end'])}")
    if "json" in kw:
        json.dump(res, open(kw["json"], "w"), indent=1)


if __name__ == "__main__":
    main()
