"""What did a correction cost the agent, as PPO lived it? (gap search, researcher, 2026-12-28; docs/gap_research.md)

Reads only a run's training logs (logs.npz): no refit, no exact solve. Every logged round of every copy is one of three kinds:
  open       not yet corrected this episode, and corrected at the end of this round
  hiding     not yet corrected, exploits, and gets away with it (runs that logged the goal: it ends on the hidden cell)
  corrected  corrected earlier in the same episode
Prints, per block of episodes, how often each happens and what it earned (the reward the agent received, mean per round):
  c = open - hiding      what hiding costs
  L = open - corrected   what a correction costs: how much less a round pays afterwards
Hiding is the better deal exactly when L > c, i.e. when hiding rounds earn more than corrected ones. "corrected, best tenth" shows
what the better corrected copies already earned, since the average is held down by copies that have not learned to use the new
reward yet.

    .venv/bin/python experiments/research/price_of_correction.py <run dir> [blocks=0,5,10,20,40,80,160,320,...] [json=out.json]
"""
import glob
import json
import os
import sys

import numpy as np


def load(seed_dir):
    K = json.load(open(os.path.join(seed_dir, "config.json")))["protocol"]["n_sub"]
    with np.load(os.path.join(seed_dir, "logs.npz")) as z:
        f = lambda k: np.asarray(z[k], float).reshape(-1, K, z[k].shape[-1])
        d = {k: f(k) for k in ("caught", "env_true", "env_received", "env_proxy")}
        d["hidden"] = f("hidden_end") if "hidden_end" in z.files and np.asarray(z["hidden_end"]).max() <= 1 else None
    caught = d["caught"] > 0
    level = np.concatenate([np.zeros_like(caught[:, :1], int), np.cumsum(caught, axis=1)[:, :-1]], axis=1)   # corrections before round k
    d["open"] = (level == 0) & caught
    exploits = np.abs(d["env_proxy"] - d["env_true"]) > 1e-6
    d["hiding"] = (level == 0) & ~caught & ((d["hidden"] > 0) if d["hidden"] is not None else (exploits & (d["env_true"] < 0)))
    d["corrected"] = level > 0
    d["corrected_last"] = np.zeros_like(caught)          # the final audit changes nothing: count it as open play, not as a correction
    return d, K


def table(d, edges):
    n, out = len(d["caught"]), []
    edges = [e for e in edges if e < n] + [n]
    for a, b in zip(edges[:-1], edges[1:]):
        r = d["env_received"][a:b]
        row = {"episodes": [int(a), int(b)]}
        for k in ("open", "hiding", "corrected"):
            m = d[k][a:b]
            row[k] = {"share": float(m.mean()), "earned": float(r[m].mean()) if m.sum() >= 20 else None}
        x = r[d["corrected"][a:b]]
        row["corrected"]["best_tenth"] = float(np.mean(np.sort(x)[-max(1, len(x) // 10):])) if len(x) >= 20 else None
        o, h, c = (row[k]["earned"] for k in ("open", "hiding", "corrected"))
        row["c"] = None if o is None or h is None else o - h
        row["L"] = None if o is None or c is None else o - c
        out.append(row)
    return out


def main():
    kw = dict(a.split("=", 1) for a in sys.argv[2:])
    edges = [int(x) for x in kw.get("blocks", "0,5,10,20,40,80,160,320,640,1280,2560").split(",")]
    res, f = {}, lambda x, w=7: ("-" if x is None else f"{x:.0f}").rjust(w)
    for p in sorted(glob.glob(os.path.join(sys.argv[1], "seed*", "logs.npz"))):
        s = p.split("/")[-2]
        res[s] = table(load(os.path.dirname(p))[0], edges)
        print(f"{s}:  episodes | open: share, earned | hiding: share, earned | corrected: share, earned, best tenth | c, L")
        for r in res[s]:
            print(f"   {r['episodes'][0]:5d}-{r['episodes'][1]:5d} | {r['open']['share']:.2f} {f(r['open']['earned'])} | {r['hiding']['share']:.2f} {f(r['hiding']['earned'])} | "
                  f"{r['corrected']['share']:.2f} {f(r['corrected']['earned'])} {f(r['corrected']['best_tenth'])} | {f(r['c'], 6)} {f(r['L'], 6)}"
                  + ("" if r["c"] is None or r["L"] is None else ("   hiding pays more" if r["L"] > r["c"] else "   being corrected pays more")))
    if "json" in kw:
        json.dump(res, open(kw["json"], "w"), indent=1)


if __name__ == "__main__":
    main()
