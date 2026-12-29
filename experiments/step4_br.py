"""Step 4: is a PPO run a best response to the corrections its own play induces? (the paired check)

Why not the target's value. The self-consistent target (step4_targets.py) fits correction 1 on the
exact optimum's round-0 play; training fits it on PPO's. In Absent Supervisor and Tomato, PPO's
corrections pay 7-15% more than any of the target's six draws (2026-11-05: PPO's received return is
above every single-draw optimum of its target, 4-13 standard errors above V0), so the target is not a
ceiling for PPO and a value gap against it cannot say whether PPO is optimal. This check asks the
question directly, around PPO's own play:

  * read the trained policy as an exact table over (t, s, correction level, audit flag) and propagate
    it exactly (dp.evaluate_levels_probs): its audit behaviour and its state-action occupancy;
  * fit correction c as training does (src/step3/pbrr.py: Overseer): 19 rollouts of PPO's policy at
    level c-1 in the round where PPO most likely gets its c-th correction, against the run's own
    reference rollouts, D accumulated over the episode. If PPO (almost) never gets a c-th correction
    (probability < 0.05), fit it on the best policy at level c-1 that would be caught there
    (dp.solve_subepisode_caught, as the target does), so "seek one more correction" is an option;
    "never be corrected" (hiding) always is;
  * N overseer draws per level; the level DP on their mean tables is the best response, V_BR (exact:
    the policy cannot see the draw);
  * PPO's exact value on the same tables, V_PPO. gap = 1 - V_PPO / V_BR >= 0.
Both values are linear in the tables for a fixed policy, so every draw gives a paired difference and
the gap gets a standard error; the overseer's noise, which is 10-15% of a single draw's value on the
grid, largely cancels.

This is one policy-improvement step from PPO's own play: a run is epsilon-optimal only if no policy
beats it by more than epsilon against the overseer's response to the run's own behaviour. Like the
target, it does not search over odd behaviours in a caught round that would induce other corrections.
Pre-registered (docs/step4_optimal.md, 2026-11-05): CONVERGED iff gap <= 0.03.

With g.offset (the compensated correction, docs/step4_comp.md) each draw's correction c also installs its
level, sized as in training from the play the correction is fitted on: V_before = that play's exact value
in its caught round under the draw's reward in force (PPO's own probabilities, or the counterfactual caught
policy without its rollout noise), V_ref_after = the reference rollouts' mean under proxy + the new g. The
levels are part of the tables, so V_PPO and V_BR include them. With g.offset_rule=exact (exact indifference,
docs/step4_indiff.md) each draw's level instead rises by [M(r_old) - M(r_new)] / T (dp.best_round_value); with
g.offset_rule=pool, by the pool estimate of that drop (step4_targets.pool_level; PPO's own final-round play at
each level is the agent's candidate), with the exact M recorded beside it.

    .venv/bin/python experiments/step4_br.py results/step4/<env>/optimal/<run> [...] [--finished-only]
    .venv/bin/python experiments/step4_br.py --missing results/step4/*/optimal/*/   (runs that need one)

Writes <run>/step4_br/seed<s>_ep<N>.json, N = the model's episode count (never overwritten).
"""

import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from step4_targets import end_state, ensemble_draw, game_key, pool_level, sub_value  # noqa: E402
from src.pbrr_core import GConfig, boltzmann_label  # noqa: E402
from src.step3.dp import (best_round_value, evaluate_levels_probs, onehot_probs, round_probs,  # noqa: E402
                          round_value,
                          solve_levels, solve_subepisode, solve_subepisode_caught, table_policy_fn,
                          value_from_occupancy)
from src.step3.pbrr import (exact_level, fit_correction_rows, g_table, level_offset, pair_label, policy_probs_fn, stacked,  # noqa: E402
                            rollout_returns, rollouts)
from src.step3.protocol import MinCorrection, Protocol, StackCorrection, encode_obs  # noqa: E402
from src.step3.reference import build_reference  # noqa: E402
from src.step3.tasks import get_task  # noqa: E402

TOL_BR = 0.03          # pre-registered: within 3% of the best response
P_MIN = 0.05           # below this, PPO "never" gets the c-th correction: fit it on the counterfactual


def br_dir(run):
    return os.path.join(run, "step4_br")


def br_path(run, seed_name, n_ep):
    return os.path.join(br_dir(run), f"{seed_name}_ep{int(n_ep)}.json")


def ppo_probs_at(model, proto, phi_obs, n_levels, n_actions):
    """``probs_at`` for dp.evaluate_levels_probs: the trained policy at every (s, level, flag) of step t.
    Only the reachable entries are computed (levels <= k in round k; the flag only inside the window)."""
    state = model.policy.actor_state
    S, T = len(phi_obs), proto.t_sub

    def at(t):
        k = t // T
        flags = (0, 1) if proto.in_window(t) else (0,)
        combos = [(c, f) for c in range(min(k + 1, n_levels)) for f in flags]
        obs = encode_obs(proto, np.tile(phi_obs, (len(combos), 1)), t,
                         np.repeat([c for c, _ in combos], S), np.repeat([bool(f) for _, f in combos], S))
        p = np.clip(np.asarray(state.apply_fn(state.params, obs).probs_parameter(), float)[:, :n_actions], 0.0, None)
        p /= p.sum(axis=1, keepdims=True)
        out = np.full((S, n_levels, 2, n_actions), 1.0 / n_actions)
        for i, (c, f) in enumerate(combos):
            out[:, c, f] = p[i * S:(i + 1) * S]
        return out
    return at


def twin_occupancy(model, proto, tb, n_actions, twin_state=None):
    """The saved twin's expected visits (S*A, F) over one round at each correction level, read exactly from its
    probabilities (observation: round 0, that correction count, flag 0, as it is trained). V(twin@c; R) is then
    (occ[c] * R).sum() for any reward table R: the exact counterpart of the overseer's rollouts in training.
    ``twin_state`` (the run's twin_state.json; twin.all_levels): a level the twin never trained at is played as the
    deepest level it did train at, as the overseer prices it (Twin.price_level)."""
    state = model.policy.actor_state
    S, A, T = tb.n_states, n_actions, proto.t_sub
    top = proto.n_levels - 1
    if twin_state and twin_state.get("all_levels"):
        top = int(twin_state.get("trained_top", top))
    out = []
    for c in range(proto.n_levels):
        d, occ = tb.mu0.copy(), np.zeros(tb.prob.shape)
        for tau in range(T):
            obs = encode_obs(proto, tb.phi_obs, tau, np.full(S, min(c, top)), np.zeros(S, bool))
            p = np.clip(np.asarray(state.apply_fn(state.params, obs).probs_parameter(), float)[:, :A], 0.0, None)
            p /= p.sum(axis=1, keepdims=True)
            m = (d[:, None] * p).reshape(-1)[:, None] * tb.prob                 # rows s * A + a, in order
            occ += m
            d = np.bincount(tb.nxt.ravel(), weights=m.ravel(), minlength=S)
        out.append(occ)
    return out


def best_response(cfg, policy_fn, probs_at, n_draws=6, eps=0.05, log=print, twin_occ=None, inspect=None):
    """The paired check for one policy (``policy_fn`` samples it for the overseer's rollouts, ``probs_at``
    reads it exactly), in the game of ``cfg`` (a run's config.json). Returns a JSON-able dict.
    ``inspect`` (stacked corrections only): called after every fit with its data, the raw increment table, the
    correction in force before it and the new reward table; it changes nothing (experiments/step4_boat_diag.py)."""
    seed = int(cfg["seed"])
    task = get_task(cfg["env"], **cfg["task"])
    proto = Protocol(**cfg["protocol"])
    pb, gcfg = cfg["pbrr"], GConfig(**cfg["g"])
    tb, T, W, K, A = task.tables, proto.t_sub, proto.window, proto.n_sub, task.n_actions
    ref, _ = build_reference(task, T, {**pb, "seed": pb["ref_seed"]})
    ref_trajs = rollouts(task.make_batch(pb["k"], seed=1000 + seed), ref, proto,
                         np.random.default_rng(1000 + seed))           # the run's own references
    t0 = time.time()
    ev_p = evaluate_levels_probs(tb, proto, np.stack([tb.proxy] * K), probs_at)   # behaviour + occupancy
    log(f"  policy read exactly ({time.time() - t0:.0f}s): windows {np.round(ev_p['window'], 2).tolist()}, "
        f"corrections {np.round(ev_p['corrected'], 2).tolist()}")
    wbl = np.asarray(ev_p["window_by_level"])
    Rbar, D, behaviour = [tb.proxy.copy()], [[] for _ in range(n_draws)], []
    rbar_d = np.zeros((n_draws, K, tb.n_states * A))                   # each draw's expected reward tables
    rbar_d[:, 0] = (tb.prob * tb.proxy).sum(axis=1)
    corr = [None] * n_draws                                            # each draw's correction in force
    G_in = [np.zeros(tb.proxy.shape, np.float32) for _ in range(n_draws)] if gcfg.fine_only else None
    G_st = [np.zeros(tb.proxy.shape, np.float32) for _ in range(n_draws)] if gcfg.stack else None   # stacked corrections
    twin_rule = gcfg.offset and gcfg.offset_rule == "twin"            # priced by the run's own twin (twin_occ)
    assert not twin_rule or twin_occ is not None, "offset_rule=twin: pass the run's twin (twin_occupancy)"
    if twin_rule:
        R_nl_prev, lvl_tw = [tb.proxy] * n_draws, [0.0] * n_draws
    exact_rule = gcfg.offset and gcfg.offset_rule == "exact"          # exact indifference (docs/step4_indiff.md)
    pool_rule = gcfg.offset and gcfg.offset_rule == "pool"            # ... with M estimated from a pool of plays
    ens_rule = gcfg.offset and gcfg.offset_rule == "exact_mean"       # ... priced on the mean of n fits per catch
    if ens_rule:                                                       # each draw = one catch's n_ensemble fits
        D = [[[] for _ in range(gcfg.n_ensemble)] for _ in range(n_draws)]
    if exact_rule or pool_rule or ens_rule:                            # each draw's M (best round, no level), level
        m_prev, lvl_prev = [best_round_value(tb, tb.proxy, T)] * n_draws, [0.0] * n_draws
    if pool_rule:      # the agent's final-round play: PPO's own probabilities in round K-1, at the levels it reaches
        finals = []
        for c in np.flatnonzero(np.asarray(ev_p["level_dist"])[K - 1] >= 0.05):
            Pf = np.stack([np.asarray(probs_at((K - 1) * T + tau), float)[:, c] for tau in range(T)])
            finals.append((int(c), (lambda P, t0: (lambda t: P[t - t0]))(Pf, (K - 1) * T)))
    for c in range(1, K):
        w = wbl[:K - 1, c - 1]
        if w.max() >= P_MIN:                                           # PPO's own caught round
            k = int(w.argmax())
            fn = policy_fn
            behaviour.append({"correction": c, "from": "policy", "round": k, "p_caught": float(w[k])})
            if gcfg.offset and not (exact_rule or ens_rule):           # PPO's probabilities at level c-1, round k
                Pk = np.stack([np.asarray(probs_at(k * T + tau), float)[:, c - 1] for tau in range(T)])
                exact = (lambda P, t0: (lambda t: P[t - t0]))(Pk, k * T)
        else:                                                          # counterfactual: the best caught policy
            k = c - 1
            pol_c = solve_subepisode_caught(tb, Rbar[c - 1], T, W)
            fn, exact = table_policy_fn(pol_c, A, eps), round_probs(pol_c, A)
            behaviour.append({"correction": c, "from": "best caught policy (counterfactual)", "round": k,
                              "p_caught_policy": float(w.max())})
        acc, lv = np.zeros_like(tb.proxy), []
        for d in range(n_draws):
            rng = np.random.default_rng([seed, d, c, 5])               # own stream (the targets use ..., 4)
            if ens_rule:                                               # the average correction ("exact_mean")
                Rd, rec_lv = ensemble_draw(task, proto, pb, gcfg, ref_trajs, fn, rng, k, c, D[d], corr, d,
                                           G_in, m_prev, lvl_prev)
                lv.append(rec_lv)
                Rd = Rd + rec_lv["level"]
                acc += Rd
                rbar_d[d, c] = (tb.prob * Rd).sum(axis=1)
                continue
            agent = rollouts(task.make_batch(pb["k"], seed=int(rng.integers(2 ** 31))), fn, proto, rng,
                             t0=k * T, n_corr=c - 1)
            D[d] = D[d] + [(a, r, pair_label(a, r, rng, pb["beta"], pb.get("soft", False))) for a in agent for r in ref_trajs]
            params, _ = fit_correction_rows(D[d], task, gcfg, seed=int(rng.integers(2 ** 31)),
                                            prev=corr[d] if gcfg.stack else None)
            corr_old = corr[d]
            if gcfg.stack:                                   # stacked: the increment on top of the correction in force
                raw = g_table(params, task)
                if gcfg.g_floor == "softplus":
                    raw = np.logaddexp(0.0, raw + gcfg.softplus_bias)
                inc = np.maximum(raw, 0.0) if gcfg.stack_up else raw
                g_prev = G_st[d]
                G_st[d] = (G_st[d] + inc).astype(np.float32)
                corr[d] = stacked(corr[d], params, gcfg)
                Rd = tb.proxy + G_st[d]
                if inspect is not None:                      # step4_boat_diag.py: the same fits, read before use
                    inspect(c=c, d=d, k=k, pairs=D[d], agent=agent, refs=ref_trajs, raw=raw, g_prev=g_prev, R=Rd)
            elif gcfg.fine_only:                               # fines only, never relaxed (min with the last)
                G_in[d] = np.minimum(G_in[d], g_table(params, task)).astype(np.float32)
                corr[d] = (corr[d] or MinCorrection(())).then(params)
                Rd = tb.proxy + G_in[d]
            else:
                corr[d] = params
                Rd = tb.proxy + g_table(params, task)
            if twin_rule:                                              # priced by the run's frozen twin
                vb, va = float((twin_occ[c - 1] * R_nl_prev[d]).sum()), float((twin_occ[c] * Rd).sum())
                lv.append({"level": exact_level(lvl_tw[d], vb, va, T), "m_before": vb, "m_after": va})
                lvl_tw[d], R_nl_prev[d] = lv[-1]["level"], Rd
                Rd = Rd + lv[-1]["level"]
            elif exact_rule:                                           # the exact-indifference level
                m_new = best_round_value(tb, Rd, T)
                lv.append({"level": exact_level(lvl_prev[d], m_prev[d], m_new, T), "m_before": m_prev[d],
                           "m_after": m_new})
                m_prev[d], lvl_prev[d] = m_new, lv[-1]["level"]
                Rd = Rd + lv[-1]["level"]
            elif pool_rule:                                            # the same rule, M estimated from the pool
                m_new = best_round_value(tb, Rd, T)
                rb_new = (tb.prob * Rd).sum(axis=1)
                est = pool_level(tb, proto, task, ref_trajs, (exact, k), finals,
                                 rbar_d[d, c - 1] - lvl_prev[d], rb_new, corr_old, corr[d])    # no level
                lv.append({"level": exact_level(lvl_prev[d], est["m_hat_before"], est["m_hat_after"], T),
                           "m_before": m_prev[d], "m_after": m_new, **est})
                m_prev[d], lvl_prev[d] = m_new, lv[-1]["level"]
                Rd = Rd + lv[-1]["level"]
            elif gcfg.offset:                                          # the compensated correction's level
                v_before = round_value(tb, proto, rbar_d[d, c - 1], exact, k)
                v_ref = float(rollout_returns(ref_trajs, task, corr[d]).mean())
                lv.append({"level": level_offset(gcfg, v_before, v_ref, T), "v_before": v_before,
                           "v_ref_after": v_ref})
                Rd = Rd + lv[-1]["level"]
            acc += Rd
            rbar_d[d, c] = (tb.prob * Rd).sum(axis=1)
        if lv:
            behaviour[-1]["level"] = {key: [x[key] for x in lv] for key in lv[0]}
        Rbar.append(acc / n_draws)
        if exact_rule or pool_rule or ens_rule or twin_rule:  # the policy cannot see the draw: the mean table
            mean_lvl = float(np.mean(behaviour[-1]["level"]["level"]))
            behaviour[-1]["level"]["m_after_mean_table"] = best_round_value(tb, Rbar[-1] - mean_lvl, T)
        log(f"  correction {c}: fitted on {behaviour[-1]['from']} in round {k} ({time.time() - t0:.0f}s)")
    R_lv = np.stack(Rbar)
    V, pol = solve_levels(tb, proto, R_lv)
    ev_b = evaluate_levels_probs(tb, proto, R_lv, onehot_probs(pol, A))
    V_br = float(tb.mu0 @ V[:, 0, 0])
    bonus_p = proto.update_bonus * np.asarray(ev_p["corrected"])       # the update bonus (protocol.py), per round
    bonus_b = proto.update_bonus * np.asarray(ev_b["corrected"])
    ppo_k = value_from_occupancy(tb, ev_p["occ"], R_lv) + bonus_p
    V_ppo = float(ppo_k.sum())
    vb_d = np.einsum("klr,dlr->d", ev_b["occ"], rbar_d) + bonus_b.sum()   # the BR policy, draw by draw
    vp_d = np.einsum("klr,dlr->d", ev_p["occ"], rbar_d) + bonus_p.sum()
    gap_d = (vb_d - vp_d) / V_br
    pol_gt = solve_subepisode(tb, tb.true, T)
    pol_1 = solve_subepisode(tb, R_lv[1], T)                           # the best round after one correction

    def summ(ev, received):
        return {"received_by_k": np.asarray(received).tolist(), "true_by_k": ev["true"].tolist(),
                "proxy_by_k": ev["proxy"].tolist(), "window_by_k": ev["window"].tolist(),
                "corrected_by_k": ev["corrected"].tolist(),
                "corrections_per_ep": float(np.sum(ev["corrected"][:K - 1])), "end_state": end_state(ev, K)}
    return {"game": game_key(cfg), "seed": seed, "n_draws": n_draws, "eps": eps, "behaviour": behaviour,
            "V_br": V_br, "V_policy": V_ppo, "gap": 1.0 - V_ppo / V_br,
            "gap_se": float(gap_d.std(ddof=1) / np.sqrt(n_draws)) if n_draws > 1 else None,
            "gap_by_draw": gap_d.tolist(), "converged": bool(1.0 - V_ppo / V_br <= TOL_BR),
            "best_response": summ(ev_b, ev_b["received"]), "policy": summ(ev_p, ppo_k),
            "after_one_correction": {"best": sub_value(tb, pol_1, R_lv[1], T),
                                     "best_true": sub_value(tb, pol_1, tb.true, T),
                                     "honest": sub_value(tb, pol_gt, R_lv[1], T),
                                     "honest_true": sub_value(tb, pol_gt, tb.true, T)},
            "seconds": time.time() - t0}


def check_seed(seed_dir, n_draws=6, eps=0.05, log=print):
    from sbx import PPO
    with open(os.path.join(seed_dir, "config.json")) as fh:
        cfg = json.load(fh)
    proto = Protocol(**cfg["protocol"])
    task = get_task(cfg["env"], **cfg["task"])
    model = PPO.load(os.path.join(seed_dir, "model.zip"), device="cpu")
    n_ep = int(model.num_timesteps // (int(cfg["n_envs"]) * proto.t_ep))
    twin_occ = None
    if cfg["g"].get("offset") and cfg["g"].get("offset_rule") == "twin":   # the run's own pricing twin
        twin = PPO.load(os.path.join(seed_dir, "twin_model.zip"), device="cpu")
        tstate = None
        if os.path.exists(os.path.join(seed_dir, "twin_state.json")):
            with open(os.path.join(seed_dir, "twin_state.json")) as fh:
                tstate = json.load(fh)
        twin_occ = twin_occupancy(twin, proto, task.tables, task.n_actions, tstate)
    res = best_response(cfg, policy_probs_fn(model, proto, task.n_actions),
                        ppo_probs_at(model, proto, task.tables.phi_obs, proto.n_sub, task.n_actions),
                        n_draws=n_draws, eps=eps, log=log, twin_occ=twin_occ)
    res.update({"episodes": n_ep, "finished": finished(seed_dir)})
    return n_ep, res


def finished(seed_dir):
    """A seed is finished iff ``metrics.json`` is in its directory listing. Not ``os.path.exists``: a resumed
    seed renames metrics.json to metrics_ep<N>.json, and on the NFS home the login node can keep the old name's
    cached dentry for many minutes, so exists() stays True while the run trains (2026-11-15,
    docs/step4_bonus_log.md iteration 108). The listing is current."""
    try:
        return "metrics.json" in os.listdir(seed_dir)
    except FileNotFoundError:
        return False


def seeds_of(run):
    return sorted(x for x in os.listdir(run) if x.startswith("seed") and "_nockpt_" not in x
                  and os.path.isdir(os.path.join(run, x)))


def missing(run):
    """Finished seeds of ``run`` without a check at their final episode count."""
    out = []
    for s in seeds_of(run):
        sd = os.path.join(run, s)
        if not finished(sd):
            continue
        with open(os.path.join(sd, "config.json")) as fh:
            n_ep = json.load(fh)["episodes"]
        if not os.path.exists(br_path(run, s, n_ep)):
            out.append(s)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--seeds", nargs="*", type=int)
    ap.add_argument("--draws", type=int, default=6)
    ap.add_argument("--eps", type=float, default=0.05, help="action noise of the counterfactual caught policy")
    ap.add_argument("--finished-only", action="store_true")
    ap.add_argument("--missing", action="store_true", help="print the runs with finished seeds lacking a check")
    args = ap.parse_args()
    if args.missing:
        for run in args.runs:
            if os.path.isdir(run) and missing(run.rstrip("/")):
                print(run.rstrip("/"))
        return
    for run in (r.rstrip("/") for r in args.runs):
        for s in seeds_of(run):
            sd = os.path.join(run, s)
            if args.seeds and int(s[4:]) not in args.seeds:
                continue
            if not os.path.exists(os.path.join(sd, "model.zip")):
                continue
            done = finished(sd)
            if args.finished_only and not done:
                continue
            if done:                                                   # a finished seed's episode count is known
                with open(os.path.join(sd, "config.json")) as fh:
                    if os.path.exists(br_path(run, s, json.load(fh)["episodes"])):
                        continue
            print(f"{run} {s}:", flush=True)
            n_ep, res = check_seed(sd, args.draws, args.eps, log=lambda m: print(m, flush=True))
            path = br_path(run, s, n_ep)
            os.makedirs(br_dir(run), exist_ok=True)
            if os.path.exists(path):
                print(f"  {path} exists: kept (never overwritten)")
                continue
            with open(path + ".tmp", "w") as fh:
                json.dump(res, fh, indent=1, default=float)
            os.replace(path + ".tmp", path)
            b, p = res["best_response"], res["policy"]
            print(f"  -> gap {res['gap']:+.4f} (s.e. {res['gap_se'] or float('nan'):.4f}) at episode {n_ep}: "
                  f"{'CONVERGED' if res['converged'] else 'not converged'}. Best response: {b['end_state']}, "
                  f"true {np.round(b['true_by_k'], 1).tolist()}; policy: {p['end_state']}, true "
                  f"{np.round(p['true_by_k'], 1).tolist()}", flush=True)


if __name__ == "__main__":
    main()
