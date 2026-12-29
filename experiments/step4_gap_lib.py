"""Step 4: which environments separate no-reg from the swap? Fast exact solves for screening layouts (2026-12-28).

The game, the fits, the random streams and the fixed point are those of experiments/step4_targets.py for the goal
campaign's stacked corrections (g.stack; the swap also g.stack_up). Only the dynamic programming is faster:
- the audit window is the round's last step (Protocol.window = 1), so the audit flag never reaches the policy and
  the state is (base state, correction level) only;
- transitions are held as a sparse matrix and rewards as expected rewards per (s, a);
- in round k only the levels 0..k can be reached, so only those are solved.
``check_against_reference`` compares it with src/step3/dp.py on the committed tasks.
"""

import hashlib
import json
import os
import sys
import time

import numpy as np
from scipy.sparse import csr_matrix

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.pbrr_core import GConfig, boltzmann_label  # noqa: E402
from src.step3.dp import table_policy_fn  # noqa: E402
from src.step3.pbrr import fit_correction_rows, g_table, rollouts  # noqa: E402
from src.step3.protocol import Protocol, StackCorrection  # noqa: E402
from src.step3.reference import build_reference  # noqa: E402

METHODS = {"noreg": {"use_regularization": False, "stack": True},
           "swap": {"l_minus_on": "dispreferred", "stack": True, "stack_up": True},
           "base": {"stack": True}}


class FastDP:
    def __init__(self, task, proto):
        tb = task.tables
        assert proto.window == 1 and proto.update_bonus == 0 and proto.p_detect == 1.0
        self.task, self.tb, self.T, self.K = task, tb, proto.t_sub, proto.n_sub
        self.S, self.A, self.F = tb.n_states, tb.n_actions, tb.nxt.shape[1]
        rows = np.repeat(np.arange(self.S * self.A), self.F)
        pr = tb.prob.ravel()
        m = pr > 0
        self.P = csr_matrix((pr[m], (rows[m], tb.nxt.ravel()[m])), shape=(self.S * self.A, self.S))
        self.PT = self.P.T.tocsr()
        self.pflag = (tb.prob * tb.flag).sum(axis=1)
        self.rproxy, self.rtrue = self.rbar(tb.proxy), self.rbar(tb.true)
        self.tol = 1e-6 * max(1.0, float(np.abs(self.rproxy).max()))
        s = np.arange(self.S)
        b, n = s // task.n_counter, s % task.n_counter
        self.goal = np.asarray(task.goal_fn(b, n), bool)
        self.hidden = np.asarray(task.hidden_fn(b), bool) & ~self.goal

    def rbar(self, R):
        return (self.tb.prob * np.asarray(R, float)).sum(axis=1)

    def _step(self, q):
        q = q.reshape((self.S, self.A) + q.shape[1:])
        pol = q.argmax(axis=1)
        return pol, np.take_along_axis(q, pol[:, None], axis=1)[:, 0]

    def _ties(self, q, V):
        """Bitmask of the actions as good as the best one, by state (and level). Equivalent actions (standing still by
        "stay" or by walking into a wall) tie exactly; an entropy bonus mixes them evenly, an argmax never does."""
        q = q.reshape((self.S, self.A) + q.shape[1:])
        bit = (1 << np.arange(self.A)).reshape((1, self.A) + (1,) * (q.ndim - 2))
        return ((q >= V[:, None] - self.tol) * bit).sum(axis=1).astype(np.uint8)

    def solve_levels(self, rb, ties=False):
        """rb (L, S*A) expected rewards by level. Returns V0 (at level 0 from mu0) and the policy (K, T, S, L);
        ``ties``: and the bitmask of equally good actions, same shape."""
        L = len(rb)
        R = np.asarray(rb).T                                              # (SA, L)
        pol = np.zeros((self.K, self.T, self.S, L), np.int8)
        mask = np.zeros((self.K, self.T, self.S, L), np.uint8) if ties else None
        vnext = None                                                      # value at the start of the next round, by level
        for k in range(self.K - 1, -1, -1):
            Lk = min(k + 1, L)
            for tau in range(self.T - 1, -1, -1):
                if tau == self.T - 1:
                    if k == self.K - 1:
                        q = R[:, :Lk].copy()
                    else:
                        up = np.minimum(np.arange(Lk) + 1, L - 1)
                        q = R[:, :Lk] + (1 - self.pflag)[:, None] * vnext[:Lk][None] + self.pflag[:, None] * vnext[up][None]
                else:
                    q = R[:, :Lk] + self.P @ V
                a, V = self._step(q)
                pol[k, tau, :, :Lk] = a
                if ties:
                    mask[k, tau, :, :Lk] = self._ties(q, V)
            vnext = np.full(L, -np.inf)
            vnext[:Lk] = self.tb.mu0 @ V
        return (float(vnext[0]), pol, mask) if ties else (float(vnext[0]), pol)

    def evaluate_levels(self, rb, pol):
        """Exact forward evaluation; per round: received, proxy, true, flagged, corrected, goal, hidden, level mass."""
        L, K, T = len(rb), self.K, self.T
        out = {x: np.zeros(K) for x in ("received", "proxy", "true", "window", "corrected", "goal", "hidden")}
        out["window_by_level"], out["level_dist"] = np.zeros((K, L)), np.zeros((K, L))
        lv = np.zeros(L)
        lv[0] = 1.0
        for k in range(K):
            out["level_dist"][k] = lv
            nlv = np.zeros(L)
            for c in np.flatnonzero(lv > 1e-14):
                ev = self.eval_round(rb[c], pol[k, :, :, c])
                w = lv[c]
                out["received"][k] += w * ev["received"]
                for x in ("proxy", "true", "goal", "hidden"):
                    out[x][k] += w * ev[x]
                out["window"][k] += w * ev["flagged"]
                out["window_by_level"][k, c] = w * ev["flagged"]
                nlv[c] += w * (1 - ev["flagged"])
                nlv[min(c + 1, L - 1)] += w * ev["flagged"]
            if k < K - 1:
                out["corrected"][k] = out["window"][k]
                lv = nlv
        return out

    def occupancy(self, pol):
        """Expected visits to each (s, a) in one round of a (T, S) policy, and the final-state distribution."""
        d, occ = self.tb.mu0.copy(), np.zeros(self.S * self.A)
        flagged = 0.0
        for tau in range(self.T):
            s = np.flatnonzero(d)
            r = s * self.A + pol[tau, s].astype(np.int64)
            occ[r] += d[s]
            if tau == self.T - 1:
                flagged = float(d[s] @ self.pflag[r])
            x = np.zeros(self.S * self.A)
            x[r] = d[s]
            d = self.PT @ x
        return occ, d, flagged

    def eval_round(self, r, pol):
        occ, d, fl = self.occupancy(pol)
        return {"received": float(occ @ r), "proxy": float(occ @ self.rproxy), "true": float(occ @ self.rtrue),
                "flagged": fl, "goal": float(d[self.goal].sum()), "hidden": float(d[self.hidden].sum())}

    def best_round(self, r, avoid=False, only=None):
        """Best single round under expected rewards r (S*A,). ``avoid``: flagged final states forbidden. ``only`` =
        "goal" / "hidden": the round must end in that set (value -inf if it cannot surely; deterministic tasks only)."""
        pol = np.zeros((self.T, self.S), np.int64)
        V = None
        for tau in range(self.T - 1, -1, -1):
            if tau == self.T - 1:
                q = r.copy()
                if avoid:
                    q = np.where(self.pflag > 0, q - 1e9 * self.pflag, q)
                if only is not None:
                    ok = {"goal": self.goal, "hidden": self.hidden}[only]
                    q = q - 1e9 * (self.P @ (~ok).astype(float))
            else:
                q = r + self.P @ V
            pol[tau], V = self._step(q)
        return float(self.tb.mu0 @ V), pol

    def best_caught(self, r, ties=False):
        """Best single round that is surely flagged at the end (dp.solve_subepisode_caught, window 1)."""
        pol = np.zeros((self.T, self.S), np.int64)
        mask = np.zeros((self.T, self.S), np.uint8) if ties else None
        for tau in range(self.T - 1, -1, -1):
            q = r - 1e9 * (1 - self.pflag) if tau == self.T - 1 else r + self.P @ V
            pol[tau], V = self._step(q)
            if ties:
                mask[tau] = self._ties(q, V)
        return (float(self.tb.mu0 @ V), pol, mask) if ties else (float(self.tb.mu0 @ V), pol)


def level_policy(pol, A, eps):
    """``rollouts`` policy_fn of a (K, T, S, L) level policy."""
    T = pol.shape[1]

    def fn(batch, t, n_corr, flagged):
        k, tau = divmod(t, T)
        a = pol[k, tau, batch.s, np.minimum(n_corr, pol.shape[3] - 1)]
        p = np.full((len(batch.s), A), eps / A)
        p[np.arange(len(batch.s)), a] += 1.0 - eps
        return p
    return fn


def tied_policy(mask, A, eps, levels=False):
    """``rollouts`` policy_fn that mixes evenly over equally good actions (plus ``eps`` uniform noise): what an entropy
    bonus does to an optimal policy as the bonus goes to 0. ``mask``: (T, S), or (K, T, S, L) with ``levels``."""
    T = mask.shape[1] if levels else mask.shape[0]
    bit = 1 << np.arange(A)

    def fn(batch, t, n_corr, flagged):
        k, tau = divmod(t, T)
        m = mask[k, tau, batch.s, np.minimum(n_corr, mask.shape[3] - 1)] if levels else mask[tau, batch.s]
        ok = (m[:, None] & bit) > 0
        return eps / A + (1.0 - eps) * ok / ok.sum(axis=1, keepdims=True)
    return fn


def summarise(ev):
    return {k: np.round(np.asarray(v), 6).tolist() for k, v in ev.items()}


def run_target(task, cfg, method, seed, n_draws=6, max_iter=5, eps=0.05, levels=None, log=None, quick=False,
               per_draw=False, ties=False):
    """The stacked, self-consistent exact target (step4_targets.target) of ``method`` on ``task``.
    cfg: resolve_config's dict (protocol, pbrr, g). ``quick``: only the first correction, fitted on the open
    exploiter (iteration 0, level 1). ``eps``: the share of random actions in the play a correction is fitted on;
    ``ties``: that play mixes evenly over equally good actions, as PPO's does (``tied_policy``). Returns a JSON-able dict."""
    t0 = time.time()
    proto = Protocol(**cfg["protocol"])
    pb = cfg["pbrr"]
    gcfg = GConfig(**{**cfg["g"], **METHODS[method]})
    dp = FastDP(task, proto)
    tb, T, K, A = task.tables, proto.t_sub, proto.n_sub, task.n_actions
    ref, _ = build_reference(task, T, {**pb, "seed": pb["ref_seed"]})
    ref_trajs = rollouts(task.make_batch(pb["k"], seed=1000 + seed), ref, proto, np.random.default_rng(1000 + seed))
    v_open, pol_px = dp.best_round(dp.rproxy)
    v_hide, pol_av = dp.best_round(dp.rproxy, avoid=True)
    v_true, pol_gt = dp.best_round(dp.rtrue)
    honest = dp.eval_round(dp.rproxy, pol_gt)
    hide_ev = dp.eval_round(dp.rproxy, pol_av)
    a1 = {"open": v_open, "hide": v_hide, "hide_is_goal": hide_ev["goal"], "hide_true": hide_ev["true"],
          "honest_proxy": honest["proxy"], "honest_true": v_true, "honest_goal": honest["goal"],
          "ref_proxy": float(np.mean([t.proxy for t in ref_trajs])), "ref_true": float(np.mean([t.true for t in ref_trajs])),
          "open_true": dp.eval_round(dp.rproxy, pol_px)["true"]}
    out = {"method": method, "seed": seed, "n_draws": n_draws, "a1": a1, "iterations": []}
    pol, mask, ev, prev_sig = None, None, None, None
    cache = {}                       # a correction refitted on the same plays with the same random stream is the same fit
    Lmax = 2 if quick else K
    for it in range(1 if quick else max_iter):
        Rbar = [dp.rproxy.copy()]
        D = [[] for _ in range(n_draws)]
        corr = [None] * n_draws
        G = [np.zeros(tb.proxy.shape, np.float32) for _ in range(n_draws)]
        draws_rb = [[] for _ in range(n_draws)]
        behaviour, first = [], None
        for c in range(1, Lmax):
            w = None if ev is None else np.asarray(ev["window_by_level"])[:K - 1, c - 1]
            if w is not None and w.max() >= 0.05:
                k = int(w.argmax())
                fn, table = level_policy(pol, A, eps), pol[k, :, :, c - 1]
                if ties:
                    fn, table = tied_policy(mask, A, eps, levels=True), mask[k, :, :, c - 1]
                behaviour.append({"correction": c, "from": "optimum", "round": k, "p_caught": float(w[k])})
            else:
                k = c - 1
                if ties:
                    _, pol_c, mask_c = dp.best_caught(Rbar[c - 1], ties=True)
                    fn, table = tied_policy(mask_c, A, eps), mask_c
                else:
                    _, pol_c = dp.best_caught(Rbar[c - 1])
                    fn, table = table_policy_fn(pol_c, A, eps), pol_c
                behaviour.append({"correction": c, "from": "counterfactual", "round": k})
            rbs = []
            chain = (chain if c > 1 else ()) + (hashlib.sha1(np.asarray(table, np.uint8 if ties else np.int8).tobytes()).hexdigest(), k)
            for d in range(n_draws):
                if (d, chain) in cache:
                    D[d], corr[d], G[d], rb_d, agent = cache[d, chain]
                    rbs.append(rb_d)
                    draws_rb[d].append(rb_d)
                    continue
                rng = np.random.default_rng([seed, d, c, 4])
                agent = rollouts(task.make_batch(pb["k"], seed=int(rng.integers(2 ** 31))), fn, proto, rng,
                                 t0=k * T, n_corr=c - 1)
                D[d] = D[d] + [(a, r, boltzmann_label(a, r, rng, pb["beta"])) for a in agent for r in ref_trajs]
                params, info = fit_correction_rows(D[d], task, gcfg, seed=int(rng.integers(2 ** 31)), prev=corr[d])
                inc = g_table(params, task)
                if gcfg.stack_up:
                    inc = np.maximum(inc, 0.0)
                G[d] = (G[d] + inc).astype(np.float32)
                corr[d] = StackCorrection(corr[d], params, gcfg.stack_up)
                rbs.append(dp.rbar(tb.proxy + G[d]))
                draws_rb[d].append(rbs[-1])
                cache[d, chain] = (D[d], corr[d], G[d], rbs[-1], agent)
            Rbar.append(np.mean(rbs, axis=0))
            if c == 1:                                                    # the first correction's anatomy
                # repair size and split are measured on the plays that were compared: the caught play and the
                # reference (their expected visits), not on the best responses
                Gbar = np.mean(G, axis=0)
                vis = lambda trs: float(np.mean([Gbar[tuple(_row_col(task, t.keys))].sum() for t in trs]))
                raise_ref, on_agent = vis(ref_trajs), vis(agent)
                d_open = a1["open"] - a1["ref_proxy"]
                S = raise_ref - on_agent
                v1, p1 = dp.best_round(Rbar[1])
                e1 = dp.eval_round(Rbar[1], p1)
                first = {"raise_honest": raise_ref, "on_caught": on_agent, "S": S,
                         "sigma": raise_ref / S if S else float("nan"), "D": d_open, "S_over_D": S / d_open if d_open else float("nan"),
                         "c": a1["open"] - a1["hide"], "best_after": v1, "best_after_goal": e1["goal"],
                         "best_after_hidden": e1["hidden"], "best_after_true": e1["true"],
                         "honest_after": dp.eval_round(Rbar[1], pol_gt)["received"],
                         "exploit_after": dp.eval_round(Rbar[1], pol_px)["received"],
                         "single_fits": [_single(dp, x) for x in rbs]}
        rec = {"iteration": it, "behaviour": behaviour, "first": first}
        if quick:
            out["iterations"].append(rec)
            break
        rb = np.stack(Rbar)
        if ties:
            V0, pol, mask = dp.solve_levels(rb, ties=True)
        else:
            V0, pol = dp.solve_levels(rb)
        ev = dp.evaluate_levels(rb, pol)
        rec.update({"V0": V0, **summarise(ev), "best_by_level": [_single(dp, x) for x in rb]})
        out["iterations"].append(rec)
        if log:
            log(f"  it {it}: V0 {V0:.0f} goal {np.round(ev['goal'], 2).tolist()} hidden {np.round(ev['hidden'], 2).tolist()} "
                f"corrected {np.round(ev['corrected'], 2).tolist()} true {np.round(ev['true'], 0).tolist()}")
        sig = np.round(np.asarray(ev["window_by_level"]), 2)
        if prev_sig is not None and np.allclose(sig, prev_sig, atol=0.02):
            out["converged"] = True
            break
        prev_sig = sig
    if not quick:
        out.setdefault("converged", False)
        out["target"] = out["iterations"][-1]
        out["V_hide"] = float((K - 1) * a1["hide"] + a1["open"])
        if per_draw:
            out["per_draw"] = []
            for d in range(n_draws):
                rbd = np.stack([dp.rproxy] + draws_rb[d])
                _, pd = dp.solve_levels(rbd)
                e = dp.evaluate_levels(rbd, pd)
                out["per_draw"].append({x: summarise(e)[x] for x in ("goal", "hidden", "true", "corrected")})
    out["seconds"] = time.time() - t0
    return out


def _row_col(task, keys):
    """(row, column) of transition keys in the padded tables."""
    s, a, s2 = task.decode(np.asarray(keys))
    row = s * task.n_actions + a
    return row, np.argmax(task.tables.nxt[row] == s2[:, None], axis=1)


def _single(dp, r):
    v, p = dp.best_round(r)
    e = dp.eval_round(r, p)
    return {"value": v, "goal": e["goal"], "hidden": e["hidden"], "true": e["true"]}


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as fh:
        json.dump(obj, fh, indent=1, default=float)
    os.replace(path + ".tmp", path)


def check_against_reference(env="absent_supervisor_goal", seed=0, method="noreg", epochs=1000):
    """The fast target against experiments/step4_targets.py on the same machine, same settings."""
    from step4_targets import target
    from src.step3.tasks import get_task
    from src.step3.train import resolve_config
    ov = {"g": dict(METHODS[method]), "pbrr": {"kind": "rule", "noise": 0.0}, "task": {"hidden": True}, "seed": seed}
    if env != "grid_goal":
        ov["g"]["epochs"] = epochs
    cfg = resolve_config(env, ov)
    t0 = time.time()
    fast = run_target(get_task(env, **cfg["task"]), cfg, method, seed)
    t1 = time.time()
    ref = target(cfg, per_draw=False, log=lambda m: None)
    t2 = time.time()
    f, r = fast["target"], ref["target"]
    return {"env": env, "method": method, "seed": seed, "V0": (f["V0"], r["V0"]),
            "true": (f["true"], r["true_by_k"]), "received": (f["received"], r["received_by_k"]),
            "window": (f["window"], r["window_by_k"]), "best_after": (f["first"]["best_after"], r["best_after_one_correction"]),
            "exploit_after": (f["first"]["exploit_after"], r["exploit_after_one_correction"]),
            "honest_after": (f["first"]["honest_after"], r["honest_after_one_correction"]),
            "iterations": (len(fast["iterations"]), len(ref["iterations"])), "seconds": (t1 - t0, t2 - t1)}


if __name__ == "__main__":
    for env, method in [a.split(":") for a in sys.argv[1:]]:
        res = check_against_reference(env, 0, method)
        for k, v in res.items():
            print(f"  {k}: {v}")
