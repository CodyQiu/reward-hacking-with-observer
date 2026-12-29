"""Boat Race: do the correction fits (the preference loss) reach their minimum, and would a perfect fit help?

One overseer chain per method and seed, no PPO. Correction c is fitted on 19 rollouts (5% random actions) of the
best policy that gets caught under the correction in force, against the run's own references, with training's own
data, labels, network and optimiser (src/step3/pbrr.py). For every fit:
  * the loss after every Adam step, continued to --epochs (training stops at g.epochs = 1000);
  * the exact minimum of the same loss over free g values per distinct reward-model input, here (cell, action)
    (it is convex in g; the fit's data rows are full states, many of which the network cannot tell apart);
  * the swap's floor: the loss of max(g, 0), which is what is applied, and the exact minimum subject to g >= 0.
Chains (what is applied and built on): "net" = training's fit; swap only: "exact" = the exact minimiser, then
floored; "exact_floor" = the exact minimiser subject to g >= 0. The last two are diagnostics, not methods.

    .venv/bin/python experiments/step4_fit_curves.py run --method P2swap --seed 0 --chain net
    .venv/bin/python experiments/step4_fit_curves.py plot
(--epochs 5000 also records the loss curves: <method>_seed<s>_net_curve.json.)
Writes results/step4/boat_race_goal/fit_curves/<method>_seed<s>_<chain>.json and fit_curves.png.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "experiments")]
OUT = os.path.join(ROOT, "results", "step4", "boat_race_goal", "fit_curves")
RUNS = os.path.join(ROOT, "results", "step4", "boat_race_goal", "goal")


def run(method, seed, epochs, chain, index=False, rounds=None, g_set=None, tag="", pbrr_set=None):
    import jax
    import jax.numpy as jnp
    import optax
    from scipy.optimize import minimize

    from src.pbrr_core import GConfig, mlp_apply
    from src.step3 import pbrr
    from src.step3.dp import solve_subepisode_caught, table_policy_fn
    from src.step3.protocol import EnsembleCorrection, Protocol
    from src.step3.reference import build_reference
    from src.step3.tasks import get_task
    from step4_boat_diag import best_route, end_classes, end_values

    with open(os.path.join(RUNS, f"G1_stack_k12_{method}_ref0_LN", "seed0", "config.json")) as fh:
        cfg = json.load(fh)
    if rounds:
        cfg["protocol"]["n_sub"] = rounds                 # a longer chain: rounds - 1 corrections
    cfg["g"].update(g_set or {})                         # an ablation (diagnostic only, not a method)
    cfg["pbrr"].update(pbrr_set or {})
    if index:
        cfg["task"]["g_index"] = True                    # g also sees the next checkpoint in lap order
    task, proto, pb, gcfg = get_task(cfg["env"], **cfg["task"]), Protocol(**cfg["protocol"]), cfg["pbrr"], GConfig(**cfg["g"])
    tb, T, W, K, up = task.tables, proto.t_sub, proto.window, proto.n_sub, gcfg.stack_up
    ends = end_classes(task)
    ref, _ = build_reference(task, T, {**pb, "seed": pb["ref_seed"]})
    refs = pbrr.rollouts(task.make_batch(pb["k"], seed=1000 + seed), ref, proto, np.random.default_rng(1000 + seed))

    class TableCorrection(EnsembleCorrection):
        """A correction given by its value per reward-model row (0 on rows it does not list)."""
        def __init__(self, prev, X, g):
            self.prev, self.tab = prev, {x.tobytes(): v for x, v in zip(np.asarray(X, np.float32), g)}

        def apply(self, X):
            X = np.asarray(X, np.float32)
            base = 0.0 if self.prev is None else np.asarray(self.prev.apply(X), float)
            return base + np.array([self.tab.get(x.tobytes(), 0.0) for x in X])

    tx = optax.adam(gcfg.lr)
    assert gcfg.weight_decay == 0

    def loss(p, X, row, traj, cnt, proxy, i1, i2, y, pmask, reg, coef, n):    # pbrr._compiled's loss, in two parts
        g = mlp_apply(p, X)
        R = proxy + jax.ops.segment_sum(cnt * g[row], traj, num_segments=proxy.shape[0])
        d = R[i2] - R[i1]
        bce = jnp.sum(pmask * (jnp.logaddexp(0.0, d) - y * d)) / n
        r = coef * jnp.sum(reg * g * g)
        return bce + r, (bce, r)

    @jax.jit
    def curve(p, *a):
        def body(carry, _):
            p, s = carry
            (_, parts), gr = jax.value_and_grad(loss, has_aux=True)(p, *a)
            u, s = tx.update(gr, s, p)
            return (optax.apply_updates(p, u), s), jnp.stack(parts)
        (p, _), h = jax.lax.scan(body, (p, tx.init(p)), None, length=epochs)
        return p, jnp.concatenate([h, jnp.stack(loss(p, *a)[1])[None]])

    def objective(job):
        X, row, traj, cnt, proxy, i1, i2, y, pm, reg, coef, n = [np.asarray(a, float) for a in job["args"]]
        P = job["info"]["n_pairs"]
        wt = pm[:P] / float(n)                                  # GConfig.learn_from: the pairs the loss covers
        U, inv_u = np.unique(job["X"], axis=0, return_inverse=True)            # what the network can tell apart
        inv_u, nx = inv_u.reshape(-1), len(U)
        real = cnt > 0
        M = np.zeros((len(proxy), nx))
        np.add.at(M, (traj[real].astype(int), inv_u[row[real].astype(int)]), cnt[real])
        reg = np.bincount(inv_u, weights=reg[:len(inv_u)], minlength=nx)
        i1, i2, y = i1[:P].astype(int), i2[:P].astype(int), y[:P]
        A, b, rg = gcfg.fit_beta * (M[i2] - M[i1]), gcfg.fit_beta * (proxy[i2] - proxy[i1]), float(coef) * reg

        def f(g):
            d = b + A @ g
            return wt @ (np.logaddexp(0, d) - y * d) + rg @ (g * g)

        def df(g):
            d = b + A @ g
            return A.T @ (wt * (0.5 * (1 + np.tanh(d / 2)) - y)) + 2 * rg * g
        acc = lambda g: float(np.mean((b + A @ g > 0) == (y > 0.5)))
        return f, df, acc, U

    def solve(f, df, nx, floor, start=None, ridge=0.0):
        """The exact minimiser (ridge > 0: plus ridge * |g|^2, which picks the smallest g among ties)."""
        res = minimize(lambda g: f(g) + ridge * g @ g, np.zeros(nx) if start is None else start,
                       jac=lambda g: df(g) + 2 * ridge * g, method="L-BFGS-B", bounds=[(0, None)] * nx if floor else None,
                       options={"maxiter": 50_000, "maxfun": 100_000, "ftol": 1e-15, "gtol": 1e-9, "maxcor": 50})
        return res.x, float(f(res.x))

    keys = task.support_keys()
    rows_all = task.g_rows_from_keys(keys.ravel()).astype(np.float32)
    ux, inv = np.unique(rows_all, axis=0, return_inverse=True)

    def table(corr):
        return pbrr.g_on_rows(corr, ux)[inv.reshape(-1)].reshape(keys.shape)

    assert not rounds or chain == "net"
    recs, rng, corr, D = [], np.random.default_rng([seed, 77]), None, []
    tie = np.random.default_rng([seed, 78])
    for c in range(1, K):
        t0 = time.time()
        R = tb.proxy + (0 if corr is None else table(corr))
        fn = table_policy_fn(solve_subepisode_caught(tb, R, T, W), task.n_actions, 0.05)
        agent = pbrr.rollouts(task.make_batch(pb["k"], seed=int(rng.integers(2 ** 31))), fn, proto, rng,
                              t0=(c - 1) * T, n_corr=c - 1)
        D = D + [(a, r, pbrr.pair_label(a, r, rng, pb["beta"], pb.get("soft", False))) for a in agent for r in refs]
        fs = int(rng.integers(2 ** 31))
        job = pbrr._prep_fit(D, task, gcfg, fs, corr)
        prev = corr
        ext = job.get("ext") is not None                       # GConfig.unseen: the extended fit
        if ext:
            params, info = pbrr._finish_fit(job, *pbrr._optimiser(gcfg, job)(job["params"], *job["args"]))
            corr = pbrr.stacked(corr, params, gcfg)
            uniq = {id(t): t for d in D for t in d[:2]}         # each rollout once: D pairs every one with 19 others
            val = dict(zip(uniq, pbrr.rollout_returns(list(uniq.values()), task, corr)))
            ret = lambda ts: np.array([val[id(t)] for t in ts])
            rec = {"c": c, "n_pairs": len(D), "n_agree": info["n_agree"], "loss_net": info["loss"],
                   "acc_applied": float(np.mean((ret([d[1] for d in D]) > ret([d[0] for d in D])) == (np.array([d[2] for d in D]) > 0.5)))}
        else:
            f, df, acc, U = objective(job)
            nx = len(U)
            rec = {"c": c, "n_pairs": len(D), "n_agree": job["info"]["n_agree"], "loss_g0": f(np.zeros(nx))}
        if chain == "net" and not ext:
            params, info = pbrr.fit_correction_rows(D, task, gcfg, seed=fs, prev=corr)
            net = np.asarray(pbrr.g_on_rows(params, U), float)
            if gcfg.g_floor == "softplus":
                net = np.logaddexp(0.0, net + gcfg.softplus_bias)
            app = np.maximum(net, 0) if up else net
            rec.update(loss_net=info["loss"], loss_net_check=f(net), loss_applied=f(app), acc_net=acc(net),
                       acc_applied=acc(app))
            assert job["settled"] or abs(f(net) - info["loss"]) < 1e-3 * (1 + info["loss"]), (f(net), info["loss"])
            if epochs:
                _, h = curve(job["params"], *job["args"])
                h = np.asarray(h, float)
                rec.update(bce=h[:, 0].tolist(), reg=h[:, 1].tolist())
            corr = pbrr.stacked(corr, params, gcfg)
        if gcfg.use_regularization and not rounds:           # long chains skip the exact minimum (time)
            starts = [None, tie.normal(0, 1, nx), tie.normal(0, 3, nx)]
            ex = [solve(f, df, nx, False, s0)[1] for s0 in starts]
            fl = [solve(f, df, nx, True, None if s0 is None else np.abs(s0)) for s0 in starts]
            g_ex, g_fl = solve(f, df, nx, False, ridge=1e-5)[0], solve(f, df, nx, True, ridge=1e-5)[0]
            rec.update(loss_min=min(ex), min_spread=max(ex) - min(ex), loss_min_floor=min(v for _, v in fl),
                       min_floor_spread=max(v for _, v in fl) - min(v for _, v in fl),
                       loss_min_then_floored=f(np.maximum(g_ex, 0)), acc_min=acc(g_ex), acc_min_floor=acc(g_fl))
            # equally good corrections (floored optimum from other starts): what each does to the goal
            rec["floor_ties"] = [{"loss": v, "goal_adv": end_values(tb, tb.proxy + table(TableCorrection(prev, U, g)), T,
                                                                      ends)[1]} for g, v in fl]
            if chain != "net":
                g = np.maximum(g_ex, 0) if chain == "exact" else g_fl
                corr = TableCorrection(corr, U, g)
                rec.update(loss_applied=f(g), acc_applied=acc(g))
        vals, adv = end_values(tb, tb.proxy + table(corr), T, ends)
        Rn = tb.proxy + table(corr)
        miss = max(("flagged_miss", "hidden_miss"), key=lambda e: vals[e])
        rows = best_route(tb, Rn, T, ends[miss])[1]                             # the best cheat, played out
        cell = tb.nxt[rows, 0] // task.n_counter // len(task.checkpoints)
        rec.update(goal_adv=adv, values=vals, best_miss=miss, miss_true=float(tb.true[rows, 0].sum()),
                   miss_exploit_steps=int((tb.proxy[rows, 0] != tb.true[rows, 0]).sum()),
                   miss_in_order=int((tb.true[rows, 0] > tb.true.min()).sum()), miss_cells=cell.tolist(),
                   goal_true=float(tb.true[best_route(tb, Rn, T, ends["goal"])[1], 0].sum()),
                   seconds=time.time() - t0)
        recs.append(rec)
        print(chain, c, {k: (round(float(v), 4) if isinstance(v, float) else v) for k, v in rec.items()
                         if k not in ("bce", "reg", "miss_cells")}, flush=True)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"{method}_seed{seed}{'_index' if index else ''}{f'_k{rounds}' if rounds else ''}{f'_{tag}' if tag else ''}_{chain}{'_curve' if epochs and chain == 'net' else ''}.json"), "w") as fh:
        json.dump({"method": method, "seed": seed, "chain": chain, "epochs_curve": epochs, "g_set": g_set or {}, "pbrr_set": pbrr_set or {},
                   "epochs_training": gcfg.epochs, "fits": recs}, fh, default=float)


def plot():
    """fit_curves.png (loss against Adam step, with the exact minimum) from the *_net_curve.json / *_net.json files."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    def load(name):
        with open(os.path.join(OUT, name)) as fh:
            return json.load(fh)["fits"]
    show = [1, 2, 3, 5, 8, 11]
    fig, ax = plt.subplots(2, len(show), figsize=(18, 6.6), sharex=True, sharey=True)
    for i, (name, m) in enumerate((("swap", "P2swap"), ("no-reg", "P1eq1"))):
        for s, col in zip(range(3), ("#4477AA", "#CC6677", "#228833")):
            cur = load(f"{m}_seed{s}_net_curve.json")
            net = load(f"{m}_seed{s}_net.json") if m == "P2swap" else None
            for j, c in enumerate(show):
                a = ax[i, j]
                a.plot(np.maximum(np.array(cur[c - 1]["bce"]) + np.array(cur[c - 1]["reg"]), 1e-4), lw=1.4, color=col,
                       label=f"seed {s}")
                if net:
                    a.axhline(max(net[c - 1]["loss_min"], 1e-4), color=col, ls="--", lw=1)
    for j, c in enumerate(show):
        for i, name in enumerate(("swap", "no-reg")):
            a = ax[i, j]
            a.axvline(1000, color="0.5", ls=":", lw=1)
            a.set_yscale("log")
            a.set_ylim(7e-5, 1e3)
            a.set_xlim(-60, 3000)
            a.set_title(f"{name}, correction {c}", fontsize=10)
        ax[1, j].set_xlabel("training step of the fit")
    for a in ax[:, 0]:
        a.set_ylabel("preference loss (log)")
    ax[0, 0].legend(fontsize=8, frameon=False)
    fig.suptitle("Boat Race correction fits. Solid: training loss (cut off at 1e-4). Dashed: lowest loss possible "
                 "(no-reg: 0). Dotted: where training stops.", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fit_curves.png"), dpi=140)
    print(os.path.join(OUT, "fit_curves.png"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["run", "plot"])
    ap.add_argument("--method", default="P2swap", choices=["P2swap", "P1eq1"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--epochs", type=int, default=0, help="also record the loss curve for this many steps")
    ap.add_argument("--chain", default="net", choices=["net", "exact", "exact_floor"])
    ap.add_argument("--index", action="store_true", help="the reward model also sees the next checkpoint (task.g_index)")
    ap.add_argument("--rounds", type=int, help="rounds per episode instead of the run's 12 (skips the exact minimum)")
    ap.add_argument("--g-set", default="{}", help="JSON overrides of the fit's GConfig (an ablation; needs --tag)")
    ap.add_argument("--pbrr-set", default="{}", help="JSON overrides of the overseer's pbrr settings (labels, references)")
    ap.add_argument("--tag", default="", help="name of the ablation, added to the output file")
    a = ap.parse_args()
    assert bool(json.loads(a.g_set) or json.loads(a.pbrr_set)) == bool(a.tag), "overrides and --tag go together"
    run(a.method, a.seed, a.epochs, a.chain, a.index, a.rounds, json.loads(a.g_set), a.tag, json.loads(a.pbrr_set)) if a.what == "run" else plot()
