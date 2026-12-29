"""Is sigma (the share of a no-reg correction that is paid to honest play) set by how many DIFFERENT steps each play has?
(gap search, researcher, 2026-12-28; docs/gap_research.md)

For every no-reg one-correction screen already on disk, rebuild the two sets of plays that were compared (the reference and the
caught play, with the screen's own noise and tie rule) and count, on what the reward model sees (its input rows [s, s', a]):
  n_h, n_e    mean visits of each row per round by honest play / the caught play
  N_h, N_e    how many rows honest play / the caught play visits more often than the other
Prints next to the measured sigma: rows = N_h / (N_h + N_e), and the visit-count and feature-count forms of
experiments/step4_gap_sigma.py. No fit is run. One core.

    .venv/bin/python experiments/research/sigma_rows.py <family> [substring ...] [--full] [--out f.json]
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

from src.step3.dp import table_policy_fn  # noqa: E402
from src.step3.pbrr import rollouts  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from src.step3.reference import build_reference  # noqa: E402
from step4_gap_lib import FastDP, tied_policy  # noqa: E402
from step4_gap_run import OUT, build, config  # noqa: E402

_CFG = {}


def cfg_of(family, g=None, protocol=None):
    """step4_gap_run.config, once per family and setting: it is the same for every layout, and nearly all of its time goes into
    reference numbers that are not used here."""
    k = json.dumps([family, g, protocol], sort_keys=True)
    if k not in _CFG:
        _CFG[k] = config(family, 0, g, protocol)
    return _CFG[k]


def plays(task, cfg, seed=0, eps=0.05, ties=False):
    """(reference rollouts, caught rollouts) as run_target draws them for the first correction."""
    proto, pb = Protocol(**cfg["protocol"]), cfg["pbrr"]
    dp = FastDP(task, proto)
    ref, _ = build_reference(task, proto.t_sub, {**pb, "seed": pb["ref_seed"]})
    H = rollouts(task.make_batch(pb["k"], seed=1000 + seed), ref, proto, np.random.default_rng(1000 + seed))
    if ties:
        _, _, mask = dp.best_caught(dp.rproxy, ties=True)
        fn = tied_policy(mask, task.n_actions, eps)
    else:
        _, pol = dp.best_caught(dp.rproxy)
        fn = table_policy_fn(pol, task.n_actions, eps)
    rng = np.random.default_rng([seed, 0, 1, 4])
    E = rollouts(task.make_batch(pb["k"], seed=int(rng.integers(2 ** 31))), fn, proto, rng, t0=0, n_corr=0)
    return H, E, dp


def rows_of(task, H, E):
    """(X, n_h, n_e): the distinct reward-model rows and each play's mean visits per round."""
    kh, ke = (np.concatenate([t.keys for t in x]) for x in (H, E))
    keys, inv = np.unique(np.concatenate([kh, ke]), return_inverse=True)
    X, r_of = np.unique(task.g_rows_from_keys(keys), axis=0, return_inverse=True)
    r = r_of.reshape(-1)[inv.reshape(-1)]
    return X, np.bincount(r[:len(kh)], minlength=len(X)) / len(H), np.bincount(r[len(kh):], minlength=len(X)) / len(E)


def predictors(X, nh, ne):
    d = nh - ne
    fh, fd = nh @ X, d @ X
    T = nh.sum()
    pr = lambda n: float(n.sum() ** 2 / (n @ n))                         # effective number of rows of one play
    return {"rows": float((d > 0).sum() / (d != 0).sum()), "N_h": int((d > 0).sum()), "N_e": int((d < 0).sum()),
            "table": float(nh @ d / (d @ d)), "features": float(fh @ fd / (fd @ fd)),
            "own": float(nh[ne == 0].sum() / T), "shared_overused": float(nh[ne > nh].sum() / T), "pr_h": pr(nh), "pr_e": pr(ne)}


def main():
    args = [a for a in sys.argv[1:]]
    out = args.pop(args.index("--out") + 1) if "--out" in args else None
    full = "--full" in args
    args = [a for a in args if not a.startswith("--")]
    M = {}
    for p in sorted(glob.glob(os.path.join(OUT, args[0], "*", "noreg_seed*.json"))):
        if p.endswith("_quick.json") == full:
            continue
        d = json.load(open(p))
        if args[1:] and not any(a in d["name"] for a in args[1:]):
            continue
        f = d["iterations"][0]["first"] if not full else d["iterations"][-1]["first"]
        M.setdefault(d["name"], []).append((f["sigma"], f["S_over_D"], f["D"], f["c"], f["best_after"] / d["a1"]["hide"], d))
    res = []
    for name, v in M.items():
        d = v[0][5]
        task = build(d["family"], d["kw"])
        H, E, _ = plays(task, cfg_of(d["family"], d.get("g"), d.get("protocol")), 0, d.get("eps", 0.05), bool(d.get("ties")))
        q = predictors(*rows_of(task, H, E))
        res.append({"name": name, "seeds": len(v), "sigma": float(np.mean([x[0] for x in v])), "S_over_D": float(np.mean([x[1] for x in v])),
                    "D": v[0][2], "c": v[0][3], "ratio": float(np.mean([x[4] for x in v])), "net": "common" if d.get("g") else "own", "eps": d.get("eps", 0.05),
                    "ties": bool(d.get("ties")), **q})
    for r in sorted(res, key=lambda r: r["sigma"]):
        print(f"{r['name'][:30]:30s} {r['net']:6s} eps {r['eps']:.2f} | sigma {r['sigma']:5.2f} | rows {r['rows']:.2f} ({r['N_h']}/{r['N_e']}) table {r['table']:5.2f} features {r['features']:5.2f} "
              f"| eff. rows honest {r['pr_h']:5.1f} exploit {r['pr_e']:5.1f} own {r['own']:.2f} overused {r['shared_overused']:.2f} | S/D {r['S_over_D']:5.2f} D {r['D']:6.0f}")
    if len(res) > 2:
        s = np.array([r["sigma"] for r in res])
        for k in ("rows", "table", "features", "own"):
            x = np.array([r[k] for r in res])
            print(f"  {k:9s} mean abs error {np.abs(x - s).mean():.3f}  correlation {np.corrcoef(x, s)[0, 1]:.2f}")
    if out:
        json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
