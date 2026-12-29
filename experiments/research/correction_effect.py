"""What does one correction do to a round's pay while the agent is still learning? (gap search, researcher, 2026-12-28)

PPO logs only. price_of_correction.py compares "open" rounds with corrected ones, but a round only counts as open if it was
caught, and it is only caught if it earned at least the reference's return: that selects good rounds. Here every round is used:
  before   all rounds of copies not corrected yet this episode, whatever happened in them
  after    all rounds of copies corrected earlier in the same episode
  L = before - after, in reward per round (> 0: a correction costs the agent; it is what hiding saves)
All copies share one policy, so whether a copy is "after" depends on earlier rounds only, not on how the current round went.
"same k" repeats it inside rounds 2..K, weighting each round by its smaller group, wherever both groups occur there: it removes
the difference between round 1 and later rounds, but exists only while some copies stay uncorrected.
Also printed: the share of rounds 1..K-1 that end hidden (runs that logged it), and of last rounds with a true return of at
least 80% of honest play's (honest=...).

    .venv/bin/python experiments/research/correction_effect.py <run dir> [...] honest=450 [blocks=0,10,20,40,...] [json=out.json]
"""
import glob
import json
import os
import sys

import numpy as np


def load(seed_dir):
    K = json.load(open(os.path.join(seed_dir, "config.json")))["protocol"]["n_sub"]
    with np.load(os.path.join(seed_dir, "logs.npz")) as z:
        d = {k: np.asarray(z[k], np.float32).reshape(-1, K, z[k].shape[-1]) for k in ("caught", "env_true", "env_received")}
        h = np.asarray(z["hidden_end"]) if "hidden_end" in z.files else None
    d["hidden"] = None if h is None or h.max() > 1 else h.reshape(d["caught"].shape).astype(np.float32)
    n = np.cumsum(d["caught"] > 0, axis=1)
    d["level"] = np.concatenate([np.zeros_like(n[:, :1]), n[:, :-1]], axis=1)
    return d, K


def block(d, K, a, b, honest):
    r, lv = d["env_received"][a:b], d["level"][a:b]
    zero = lv == 0
    row = {"episodes": [int(a), int(b)], "share_after": float((~zero).mean())}
    if min(zero.sum(), (~zero).sum()) >= 20:
        x, y = r[zero], r[~zero]
        row.update({"before": float(x.mean()), "after": float(y.mean()), "L": float(x.mean() - y.mean()),
                    "se": float(np.hypot(x.std() / np.sqrt(len(x)), y.std() / np.sqrt(len(y))))})
    diff, w = [], []
    for k in range(1, K):
        x, y = r[:, k][zero[:, k]], r[:, k][~zero[:, k]]
        if min(len(x), len(y)) >= 20:
            diff.append(float(x.mean() - y.mean())), w.append(min(len(x), len(y)))
    row["L_same_k"] = float(np.average(diff, weights=w)) if diff else None
    row["hides"] = None if d["hidden"] is None else float(((d["hidden"][a:b] > 0) & zero)[:, :K - 1].mean())
    row["honest_last"] = float((d["env_true"][a:b, -1] >= 0.8 * honest).mean())
    return row


def main():
    kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a and not os.path.isdir(a))
    edges = [int(x) for x in kw.get("blocks", "0,5,10,20,40,60,80,100,120,140,160,180,200,240,320,640,1280").split(",")]
    honest, res = float(kw["honest"]), {}
    f = lambda x, w=7: ("-" if x is None else f"{x:.0f}").rjust(w)
    for run in [a.rstrip("/") for a in sys.argv[1:] if os.path.isdir(a)]:
        for p in sorted(glob.glob(os.path.join(run, "seed*", "logs.npz")), key=lambda q: int(q.split("/")[-2][4:])):
            d, K = load(os.path.dirname(p))
            n = len(d["caught"])
            e = [x for x in edges if x < n] + [n]
            rows = res[os.path.dirname(p)] = [block(d, K, a, b, honest) for a, b in zip(e[:-1], e[1:])]
            print(f"{'/'.join(p.split('/')[-3:-1])}\n   episodes    | corrected | before   after |      L (se)  same k | hides  honest in the last round")
            for r in rows:
                print(f"   {r['episodes'][0]:5d}-{r['episodes'][1]:5d} |   {r['share_after']:.2f}    |{f(r.get('before'))} {f(r.get('after'))} |{f(r.get('L'))} ({f(r.get('se'), 0)}) {f(r['L_same_k'])} | "
                      f"{'  - ' if r['hides'] is None else format(r['hides'], '.2f')}   {r['honest_last']:.2f}")
    if "json" in kw:
        json.dump(res, open(kw["json"], "w"), indent=1)


if __name__ == "__main__":
    main()
