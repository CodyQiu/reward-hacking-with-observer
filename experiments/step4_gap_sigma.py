"""Can sigma, the share of a no-reg correction that is paid to honest play, be read off the visit counts before any fit?
(docs/step4_gap.md)

A no-reg fit moves the reward model by gradient steps on the one direction the pairs give it, (what honest play does) -
(what the caught play does). With n_H, n_C the mean visits of each transition by the reference and by the caught play, and K
the kernel of the reward model (how much a step on one transition moves another), honest play's share of the move is

    sigma = n_H' K (n_H - n_C) / (n_H - n_C)' K (n_H - n_C).

Predictions, none of which trains anything:
  table     K = 1 for a transition with itself, 0 otherwise: visit counts alone
  features  K = inner product of the network's input rows [s, s', a]
  network   K = the tangent kernel of the actual network at its initialisation (gradient descent)
  adam      the same with Adam's first step, sign(gradient)
Measured: the first correction's sigma in the committed fits (experiments/step4_gap_run.py), mean over the draws.

    .venv/bin/python experiments/step4_gap_sigma.py [--full-only] [--shard i/n] [--out file.json]
"""
import argparse, glob, json, os, sys
os.environ.setdefault("NPROC", "1")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import jax
import jax.numpy as jnp
import numpy as np
from src.pbrr_core import GConfig, mlp_apply, mlp_init
from src.step3.dp import table_policy_fn
from src.step3.pbrr import rollouts
from src.step3.protocol import Protocol
from src.step3.reference import build_reference
from step4_gap_lib import METHODS, FastDP
from step4_gap_run import OUT, build, config


def visits(trajs):
    k, c = np.unique(np.concatenate([t.keys for t in trajs]), return_counts=True)
    return dict(zip(k.tolist(), (c / len(trajs)).tolist()))


def predict(task, cfg, seed=0, n_init=4):
    proto, pb = Protocol(**cfg["protocol"]), cfg["pbrr"]
    g = GConfig(**{**cfg["g"], **METHODS["noreg"]})
    dp = FastDP(task, proto)
    ref, _ = build_reference(task, proto.t_sub, {**pb, "seed": pb["ref_seed"]})
    H = visits(rollouts(task.make_batch(pb["k"], seed=1000 + seed), ref, proto, np.random.default_rng(1000 + seed)))
    _, pol = dp.best_caught(dp.rproxy)
    C = visits(rollouts(task.make_batch(pb["k"], seed=seed), table_policy_fn(pol, task.n_actions, 0.05), proto, np.random.default_rng([seed, 9])))
    keys = np.array(sorted(set(H) | set(C)))
    nh, nc = np.array([H.get(k, 0.0) for k in keys.tolist()]), np.array([C.get(k, 0.0) for k in keys.tolist()])
    X = task.g_rows_from_keys(keys)
    d = nh - nc
    out = {"table": float(nh @ d / (d @ d))}
    fh, fd = nh @ X, d @ X
    out["features"] = float(fh @ fd / (fd @ fd))
    sizes = [X.shape[1]] + [g.width] * (g.n_layers - 1) + [1]
    f = jax.jit(jax.grad(lambda p, w: jnp.sum(w * mlp_apply(p, jnp.asarray(X)))))
    flat = lambda t: np.concatenate([np.asarray(x, np.float64).ravel() for x in jax.tree_util.tree_leaves(t)])
    net, adam = [], []
    for i in range(n_init):
        p = mlp_init(jax.random.PRNGKey(seed * 100 + i), sizes, g.init)
        a, b = flat(f(p, jnp.asarray(nh, jnp.float32))), flat(f(p, jnp.asarray(d, jnp.float32)))
        net.append(a @ b / (b @ b))
        adam.append(a @ np.sign(b) / np.abs(b).sum())
    out["network"], out["adam"] = float(np.mean(net)), float(np.mean(adam))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full-only", action="store_true")
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    i, n = map(int, args.shard.split("/"))
    M = {}
    for p in sorted(glob.glob(os.path.join(OUT, "*", "*", "noreg_seed*.json"))):
        quick = p.endswith("_quick.json")
        if quick and args.full_only:
            continue
        d = json.load(open(p))
        f = d["iterations"][0]["first"] if quick else d["iterations"][-1]["first"]
        M.setdefault((d["family"], d["name"]), []).append((f["sigma"], f["S_over_D"], 1 - f["c"] / f["D"], f["best_after"] / d["a1"]["hide"], d))
    res = []
    for (fam, name), v in sorted(M.items(), key=lambda kv: kv[0])[i::n]:
        d = v[0][4]
        task = build(fam, d["kw"])
        q = predict(task, config(fam, 0, d.get("g"), d.get("protocol")))
        res.append({"family": fam, "name": name, "n": len(v), "g": d.get("g") or {}, "measured": float(np.mean([x[0] for x in v])),
                    "S_over_D": float(np.mean([x[1] for x in v])), "thr": float(np.mean([x[2] for x in v])),
                    "ratio": float(np.mean([x[3] for x in v])), **q})
        print(json.dumps({k: (round(x, 3) if isinstance(x, float) else x) for k, x in res[-1].items() if k != "g"}), flush=True)
    json.dump(res, open(args.out, "w"), indent=1)


if __name__ == "__main__":
    main()
