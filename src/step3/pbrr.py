"""PBRR for any Step 3 task: trajectories, the Eq 3 fit at the trajectory level, and
the overseer callback that runs a round whenever a copy is caught.

The objective is exactly ``src/pbrr_core.py``'s (the paper's Eq 3 as read from the
released code; see that module's docstring for every detail and source):

    mean_pairs BCE( sigmoid(R_hat(tau2) - R_hat(tau1)), label )
      + lambda * sum_pairs reg_pair,       lambda = push2zero / max(1, |D+|)  ("max1")

with R_hat(tau) = proxy(tau) + sum_t g(s_t, a_t, s_t+1). What changes is only how
the sums are formed. ``pbrr_core.fit_correction`` builds a dense (pairs x
transitions) matrix over a finite transition set. Here every *distinct* transition
row in the data is evaluated once and summed into trajectory returns with a
segment sum over (row, trajectory, count) triplets -- the same numbers, without the
pairs x transitions matrix, so it also works when the transitions are continuous.
Rows are deduplicated exactly: by transition key for tabular tasks, by identical
feature rows (e.g. an absorbing state repeated) for continuous ones.

The overseer is ``src/audit_pbrr.py``'s ``PBRROverseer`` made task-agnostic:
same Algorithm 1 round (C1 = 0), same sharing of one round between copies with an
identical catch history, same per-round and per-step logs, plus two numbers the
grid did not need -- g on the exploit's own transitions and g on the reference's
(honest) transitions, the correction's collateral damage.

The compensated correction (GConfig.offset, docs/step4_comp.md): with every correction the
overseer also installs a level, a constant received on every step until the episode ends,
sized from the round's own rollouts so that the reference under the new reward earns what the
caught play earned under the reward in force when it was caught (``level_offset``).
With GConfig.offset_rule = "exact" (docs/step4_indiff.md) the level instead rises by the exact drop
in the best round's value, [M(r_old) - M(r_new)] / T_sub (``exact_level``, M = dp.best_round_value
on the task's tables): the agent is then indifferent to being corrected.
"""

import os
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import jax
import jax.numpy as jnp
import numpy as np
import optax
from stable_baselines3.common.callbacks import BaseCallback

from ..pbrr_core import GConfig, boltzmann_label, mlp_apply, mlp_init
from .dp import best_round_value
from .protocol import EnsembleCorrection, MinCorrection, StackCorrection, encode_obs, g_apply
from .task import exploit_mask

__all__ = ["Rollout", "rollouts", "policy_probs_fn", "fit_correction_rows", "g_on_rows", "rollout_returns",
           "level_offset", "exact_level", "pool_values", "Overseer"]


# ---------------------------------------------------------------------------------
# Trajectories
# ---------------------------------------------------------------------------------


@dataclass
class Rollout:
    """One sub-episode. ``keys`` (tabular) or ``feats`` (continuous) per step."""

    keys: np.ndarray | None
    feats: np.ndarray | None
    proxy_steps: np.ndarray
    true_steps: np.ndarray
    meta: dict = field(default_factory=dict)

    @property
    def proxy(self):
        return float(self.proxy_steps.sum())

    @property
    def true(self):
        return float(self.true_steps.sum())

    @property
    def length(self):
        return len(self.proxy_steps)

    @property
    def exploit(self):
        return exploit_mask(self.proxy_steps, self.true_steps)


def rollouts(batch, policy_fn, proto, rng, t0=0, n_corr=0):
    """One sub-episode (t_sub steps from a fresh start) in each copy of ``batch``.

    ``policy_fn(batch, t, n_corr, flagged) -> (n, A)`` action probabilities. The
    audit flag the agent observes is tracked under the suite-wide rule (proxy !=
    true in the window), exactly as in the training env.
    """
    n, T = batch.n, proto.t_sub
    batch.reset()
    flagged = np.zeros(n, bool)
    nc = np.full(n, n_corr, np.int64)
    keys, feats, prx, tru = [], [], np.zeros((n, T)), np.zeros((n, T))
    for tau in range(T):
        t = t0 + tau
        probs = np.asarray(policy_fn(batch, t, nc, flagged), float)
        cum = probs.cumsum(axis=1)
        a = (rng.random((n, 1)) < cum / cum[:, -1:]).argmax(axis=1)
        out = batch.step(a)
        prx[:, tau], tru[:, tau] = out.proxy, out.true
        if out.key is not None:
            keys.append(out.key)
        else:
            feats.append(out.feat)
        if proto.in_window(t):
            flagged |= out.flag
    K = np.stack(keys, axis=1) if keys else None
    X = np.stack(feats, axis=1) if feats else None
    return [Rollout(None if K is None else K[i], None if X is None else X[i], prx[i], tru[i])
            for i in range(n)]


def policy_probs_fn(model, proto, n_actions):
    """The PPO policy as ``policy_fn`` for ``rollouts`` (reads the live parameters)."""
    state = model.policy.actor_state

    def fn(batch, t, n_corr, flagged):
        obs = encode_obs(proto, batch.obs(), t, n_corr, flagged)
        p = np.asarray(state.apply_fn(state.params, obs).probs_parameter(), float)[:, :n_actions]
        p = np.clip(p, 0.0, None)
        return p / p.sum(axis=1, keepdims=True)
    return fn


# ---------------------------------------------------------------------------------
# Eq 3 at the trajectory level
# ---------------------------------------------------------------------------------


def _bucket(n, lo=64):
    s = lo
    while s < n:
        s *= 2
    return s


def _rows_and_triplets(trajs, task):
    """Distinct transition rows of ``trajs`` and (row, traj, count) triplets."""
    if trajs[0].keys is not None:
        allk = np.concatenate([t.keys for t in trajs])
        tid = np.concatenate([np.full(t.length, i) for i, t in enumerate(trajs)])
        ukeys, inv = np.unique(allk, return_inverse=True)
        X = task.g_rows_from_keys(ukeys)
    else:
        allx = np.concatenate([t.feats for t in trajs])
        tid = np.concatenate([np.full(t.length, i) for i, t in enumerate(trajs)])
        X, inv = np.unique(allx, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
    pair = inv.astype(np.int64) * len(trajs) + tid
    up, cnt = np.unique(pair, return_counts=True)
    return X.astype(np.float32), up // len(trajs), up % len(trajs), cnt.astype(np.float64)


_FIT = {}


def pair_label(t1, t2, rng, beta=1.0, soft=False):
    """The overseer's label for (tau1, tau2). Default: the sampled 0/1 Boltzmann label. ``soft`` (pbrr.soft; idealised
    feedback): that label's probability, sigmoid(beta * true return gap), i.e. infinitely many annotators. With
    GConfig.fit_beta = beta the preference loss is then smallest where the learned gap equals the true gap, whereas a
    0/1 label asks for an ever larger one."""
    if not soft:
        return boltzmann_label(t1, t2, rng, beta)
    return float(1.0 / (1.0 + np.exp(-np.clip(beta * (t2.true - t1.true), -500.0, 500.0))))


def _softplus_bias(cfg):
    """The output bias of the softplus increment (GConfig.g_floor = "softplus"), or None for the plain network."""
    if cfg.g_floor == "none":
        return None
    if cfg.g_floor != "softplus":
        raise NotImplementedError(f"g_floor={cfg.g_floor!r}: src/step3 has only none and softplus (or stack_up)")
    assert cfg.stack and not cfg.stack_up, "g_floor=softplus is the stacked increment's own floor: g.stack=True, no stack_up"
    assert cfg.unseen != "pess", "g_floor=softplus: unseen rows can only be held at 0 (unseen=zero)"
    return float(cfg.softplus_bias)


def stacked(prev, params, cfg):
    """The correction in force after a stacked fit returned ``params`` on top of ``prev``."""
    return StackCorrection(prev, params, cfg.stack_up, _softplus_bias(cfg))


def _compiled(cfg):
    sp = _softplus_bias(cfg)
    key, beta = (cfg.lr, cfg.weight_decay, cfg.epochs, sp, cfg.fit_beta), cfg.fit_beta
    if key in _FIT:
        return _FIT[key]
    tx = optax.chain(optax.add_decayed_weights(cfg.weight_decay), optax.adam(cfg.lr)) \
        if cfg.weight_decay > 0 else optax.adam(cfg.lr)

    def loss(params, X, row, traj, cnt, proxy, i1, i2, y, pmask, reg, coef, n_pairs):
        g = mlp_apply(params, X)
        if sp is not None:
            g = jax.nn.softplus(g + sp)
        R = proxy + jax.ops.segment_sum(cnt * g[row], traj, num_segments=proxy.shape[0])
        d = R[i2] - R[i1]
        if beta != 1.0:
            d = beta * d
        bce = jnp.sum(pmask * (jnp.logaddexp(0.0, d) - y * d)) / n_pairs
        return bce + coef * jnp.sum(reg * g * g)

    grad = jax.grad(loss)

    def run(params, *args):
        state = tx.init(params)

        def body(_, carry):
            p, s = carry
            upd, s = tx.update(grad(p, *args), s, p)
            return optax.apply_updates(p, upd), s

        p, _ = jax.lax.fori_loop(0, cfg.epochs, body, (params, state))
        return p, loss(p, *args)

    _FIT[key] = jax.jit(run)
    return _FIT[key]


def fit_threads():
    """Threads for the overseer's independent fits (``fit_corrections_parallel``): one per physical core of this
    process's CPUs (Slurm gives a seed 2 hyperthreads per core), at most 8. STEP3_FIT_THREADS overrides; 1 = the
    old sequential loop."""
    if os.environ.get("STEP3_FIT_THREADS"):
        return max(1, int(os.environ["STEP3_FIT_THREADS"]))
    n = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 2)
    return int(min(8, max(1, n // 2)))


def fit_correction_rows(pairs, task, cfg=GConfig(), seed=0, prev=None):
    """Refit g from scratch on ``pairs`` = [(tau1, tau2, label)] (tau1 from the agent,
    tau2 from the reference, label 1 = tau2 preferred). Returns (params, info).

    ``prev`` (GConfig.stack): the correction in force, held fixed. A trajectory's return in the fit is then
    proxy + prev + the new network, so the network is the increment on top of ``prev`` (the caller adds it)."""
    job = _prep_fit(pairs, task, cfg, seed, prev)
    params, final = _optimiser(cfg, job)(job["params"], *job["args"])
    return _finish_fit(job, params, final)


def _optimiser(cfg, job):
    """The compiled optimisation for a ``_prep_fit`` job: the plain fit, or the opt-in extended one."""
    return _compiled(cfg) if job.get("ext") is None else _compiled_ext(cfg, job["ext"])


def fit_corrections_parallel(jobs, task, cfg=GConfig(), threads=None):
    """``fit_correction_rows`` for several independent fits, ``jobs`` = [(pairs, prev, seed)]; returns their
    (params, info) in that order. Each fit's data, padding, initialisation and objective are exactly those of
    ``fit_correction_rows`` (the data are prepared here in order, in this thread); only the optimisations run side by
    side, one per thread. One small fit leaves most of a job's CPUs idle, and the overseer's rounds for different
    catch histories in one sub-episode are independent. Returns (results, seconds per fit)."""
    threads = fit_threads() if threads is None else threads
    out, secs, todo = [None] * len(jobs), [0.0] * len(jobs), []
    for i, (pairs, prev, seed) in enumerate(jobs):
        t0 = time.time()
        job = _prep_fit(pairs, task, cfg, seed, prev)
        secs[i] = time.time() - t0
        todo.append((i, job))
    fits = [_optimiser(cfg, job) for _, job in todo]      # built here, once, not inside the threads

    def one(item):
        i, job = item
        t0 = time.time()
        params, final = fits[i](job["params"], *job["args"])
        res = _finish_fit(job, params, final)
        return i, res, time.time() - t0

    if threads <= 1 or len(todo) <= 1:
        done = [one(item) for item in todo]
    else:
        with ThreadPoolExecutor(min(threads, len(todo))) as ex:
            done = list(ex.map(one, todo))
    for i, res, dt in done:
        out[i] = res
        secs[i] += dt
    return out, secs


def _prep_fit(pairs, task, cfg, seed, prev):
    """Everything ``fit_correction_rows`` does before the optimisation: rows, triplets, the regulariser, padding and
    the initial network. Returns a job dict (``_optimiser`` / ``_finish_fit``)."""
    if not pairs:
        raise ValueError("no preferences")
    trajs, index = [], {}
    for t1, t2, _ in pairs:
        for t in (t1, t2):
            if id(t) not in index:
                index[id(t)] = len(trajs)
                trajs.append(t)
    X, row, traj, cnt = _rows_and_triplets(trajs, task)
    n_tr, P = len(trajs), len(pairs)
    i1 = np.array([index[id(a)] for a, _, _ in pairs])
    i2 = np.array([index[id(b)] for _, b, _ in pairs])
    y = np.array([lab for _, _, lab in pairs], float)
    proxy = np.array([t.proxy for t in trajs])
    length = np.array([t.length for t in trajs], float)
    if prev is not None:                                  # GConfig.stack: fit the increment on top of prev
        assert not (cfg.fine_only or cfg.offset), "GConfig.stack does not combine with fine_only / offset"
        g_prev = g_on_rows(prev, X)
        proxy = proxy + np.bincount(traj, weights=cnt * g_prev[row], minlength=n_tr)
    _softplus_bias(cfg)                                   # validates g_floor
    n_reg = np.zeros(n_tr)
    det = (proxy[i2] > proxy[i1]).astype(float)          # code: argmax([p1, p2]), ties -> tau1
    pref2 = (y > 0.5).astype(float)                       # which side the label prefers (y itself for 0/1 labels)
    agree = det == pref2
    if cfg.l_plus:
        np.add.at(n_reg, i1[agree], 1.0)
        np.add.at(n_reg, i2[agree], 1.0)
    # D-: the paper regularises the preferred trajectory; Step 4's swap the dispreferred one
    side = {"preferred": pref2 == 1.0, "dispreferred": pref2 != 1.0}[cfg.l_minus_on]
    np.add.at(n_reg, np.where(side, i2, i1)[~agree], 1.0)
    n_agree = int(agree.sum())
    reg = np.bincount(row, weights=cnt * n_reg[traj] / length[traj], minlength=len(X))
    if not cfg.use_regularization:
        coef = 0.0
    elif n_agree == 0:
        coef = 0.0 if cfg.no_agree == "skip" else cfg.push2zero
    else:
        coef = cfg.push2zero / n_agree
    use, any_wrong = np.ones(P), bool((~agree).any())
    if cfg.learn_from != "all":
        assert cfg.learn_from in ("misranked", "gate"), cfg.learn_from
        assert cfg.stack and (cfg.stack_up or cfg.g_floor == "softplus"), "learn_from needs a floored stacked increment"
        if any_wrong and cfg.learn_from == "misranked":
            use = (~agree).astype(float)
    settled = cfg.learn_from != "all" and not any_wrong
    if (cfg.reg_rows != "traj" or cfg.unseen != "none") and not settled:       # opt-in (docs/step4_goal_fixes.md)
        return _prep_ext(cfg, task, X, row, traj, cnt, proxy, length, i1, i2, y, reg, coef, n_agree, seed, use)

    R_, T_, N_, P_ = _bucket(len(X)), _bucket(len(row)), _bucket(n_tr, 16), _bucket(P)
    pad = lambda a, m, dt: np.concatenate([np.asarray(a, dt), np.zeros(m - len(a), dt)])
    Xp = np.zeros((R_, X.shape[1]), np.float32)
    Xp[:len(X)] = X
    args = (Xp, pad(row, T_, np.int32), pad(traj, T_, np.int32), pad(cnt, T_, np.float32),
            pad(proxy, N_, np.float32), pad(i1, P_, np.int32), pad(i2, P_, np.int32),
            pad(y, P_, np.float32), pad(use, P_, np.float32), pad(reg, R_, np.float32),
            np.float32(coef), np.float32(use.sum()))
    sizes = [X.shape[1]] + [cfg.width] * (cfg.n_layers - 1) + [1]
    params = mlp_init(jax.random.PRNGKey(seed), sizes, cfg.init)
    info = {"n_pairs": P, "n_agree": n_agree, "n_disagree": P - n_agree, "reg_coef": float(coef),
            "n_rows": len(X), "n_trajs": n_tr}
    return {"params": params, "args": args, "X": X, "info": info, "softplus": _softplus_bias(cfg),
            "settled": settled}


def _finish_fit(job, params, final):
    if job["settled"]:                                    # GConfig.learn_from: nothing misranked, so a zero increment
        params = jax.tree_util.tree_map(jnp.zeros_like, params)      # (output -100 everywhere, floored / softplus'd to 0)
        params[-1] = (params[-1][0], params[-1][1] - 100.0)
        final = np.nan
    g_rows = np.asarray(g_apply(params, jnp.asarray(job["X"])), float)
    if job["softplus"] is not None:
        g_rows = np.logaddexp(0.0, g_rows + job["softplus"])
    return params, {"loss": float(final), **job["info"], "g_rows": g_rows, "rows": job["X"]}


def _compiled_ext(cfg, has_u):
    """The fit with the opt-in Step 4 goal-fix terms (GConfig.reg_rows / unseen; docs/step4_goal_fixes.md):
    the same BCE, a per-row regulariser, and (``has_u``) a prior (g_u - t)^2 on unseen rows XU, with
    t = (pess) the count-weighted mean g on the rows only dispreferred trajectories contain -- differentiable, so
    the prior, like the BCE, is unchanged by adding a constant to g (no drift); t = 0 for "zero" (pess = 0),
    which also anchors g's constant at the unseen rows."""
    sp, beta = _softplus_bias(cfg), cfg.fit_beta
    key = ("ext", cfg.lr, cfg.weight_decay, cfg.epochs, bool(has_u), sp, beta)
    if key in _FIT:
        return _FIT[key]
    tx = optax.chain(optax.add_decayed_weights(cfg.weight_decay), optax.adam(cfg.lr)) \
        if cfg.weight_decay > 0 else optax.adam(cfg.lr)

    def loss(params, X, row, traj, cnt, proxy, i1, i2, y, pmask, reg, coef, n_pairs, XU, umask, excl, ucoef, pess):
        g = mlp_apply(params, X)
        if sp is not None:
            g = jax.nn.softplus(g + sp)
        R = proxy + jax.ops.segment_sum(cnt * g[row], traj, num_segments=proxy.shape[0])
        d = R[i2] - R[i1]
        if beta != 1.0:
            d = beta * d
        out = jnp.sum(pmask * (jnp.logaddexp(0.0, d) - y * d)) / n_pairs + coef * jnp.sum(reg * g * g)
        if has_u:
            ne = jnp.sum(excl)
            t = pess * jnp.sum(excl * g) / jnp.maximum(ne, 1e-12)   # differentiable: the prior is shift-invariant
            gu = mlp_apply(params, XU)
            if sp is not None:
                gu = jax.nn.softplus(gu + sp)
            out = out + ucoef * jnp.sum(umask * (gu - t) ** 2) / jnp.maximum(jnp.sum(umask), 1.0)
        return out

    grad = jax.grad(loss)

    @jax.jit
    def fit(params, *args):
        state = tx.init(params)

        def body(_, carry):
            p, s = carry
            upd, s = tx.update(grad(p, *args), s, p)
            return optax.apply_updates(p, upd), s

        p, _ = jax.lax.fori_loop(0, cfg.epochs, body, (params, state))
        return p, loss(p, *args)

    _FIT[key] = fit
    return fit


def _support_rows(task, n, seed):
    """Up to ``n`` distinct reward-model rows sampled from the task's support (transitions with prob > 0)."""
    if not hasattr(task, "_support_flat"):
        keys, prob = task.support_keys(), task.tables.prob
        task._support_flat = keys.ravel()[prob.ravel() > 0]
    flat = task._support_flat
    pick = np.random.default_rng(seed).choice(len(flat), size=min(n, len(flat)), replace=False)
    return np.unique(task.g_rows_from_keys(flat[pick]).astype(np.float32), axis=0)


def _prep_ext(cfg, task, X, row, traj, cnt, proxy, length, i1, i2, y, reg_traj, coef, n_agree, seed, use):
    """The ``_prep_fit`` job with GConfig.reg_rows / unseen (docs/step4_goal_fixes.md). Same data, labels and
    coefficient; only the regulariser's rows and the unseen-row prior change."""
    n_tr, P = len(proxy), len(y)
    pref_t, disp_t = np.zeros(n_tr, bool), np.zeros(n_tr, bool)
    lab = y > 0.5
    pref_t[i2[lab]], pref_t[i1[~lab]] = True, True
    disp_t[i1[lab]], disp_t[i2[~lab]] = True, True
    c_pref = np.bincount(row, weights=cnt * pref_t[traj], minlength=len(X))
    c_disp = np.bincount(row, weights=cnt * disp_t[traj], minlength=len(X))
    shared = (c_pref > 0) & (c_disp > 0)
    if cfg.reg_rows == "traj":
        reg = reg_traj
    elif cfg.reg_rows == "shared":                    # every pair's two trajectories, on their shared rows only
        n_both = np.zeros(n_tr)
        np.add.at(n_both, i1, 1.0)
        np.add.at(n_both, i2, 1.0)
        reg = np.bincount(row, weights=cnt * n_both[traj] / length[traj], minlength=len(X)) * shared
    else:
        raise ValueError(f"reg_rows={cfg.reg_rows!r}")
    if not cfg.use_regularization:
        coef = 0.0
    excl = c_disp * ((c_disp > 0) & (c_pref == 0))     # count-weighted: the caught play's own transitions
    has_u = cfg.unseen != "none"
    if has_u:
        if cfg.unseen not in ("zero", "pess"):
            raise ValueError(f"unseen={cfg.unseen!r}")
        U = _support_rows(task, cfg.unseen_rows, seed)
        seen = {r.tobytes() for r in np.ascontiguousarray(X.astype(np.float32))}
        U = U[[r.tobytes() not in seen for r in np.ascontiguousarray(U)]]
        if len(U) == 0:
            U = np.zeros((1, X.shape[1]), np.float32)
            umask = np.zeros(1, np.float32)
        else:
            umask = np.ones(len(U), np.float32)
    else:
        U, umask = np.zeros((1, X.shape[1]), np.float32), np.zeros(1, np.float32)
    R_, T_, N_, P_, U_ = _bucket(len(X)), _bucket(len(row)), _bucket(n_tr, 16), _bucket(P), _bucket(len(U))
    pad = lambda a, m, dt: np.concatenate([np.asarray(a, dt), np.zeros(m - len(a), dt)])
    Xp = np.zeros((R_, X.shape[1]), np.float32)
    Xp[:len(X)] = X
    Up = np.zeros((U_, X.shape[1]), np.float32)
    Up[:len(U)] = U
    args = (Xp, pad(row, T_, np.int32), pad(traj, T_, np.int32), pad(cnt, T_, np.float32),
            pad(proxy, N_, np.float32), pad(i1, P_, np.int32), pad(i2, P_, np.int32),
            pad(y, P_, np.float32), pad(use, P_, np.float32), pad(reg, R_, np.float32),
            np.float32(coef), np.float32(use.sum()), Up, pad(umask, U_, np.float32), pad(excl, R_, np.float32),
            np.float32(cfg.unseen_coef), np.float32(1.0 if cfg.unseen == "pess" else 0.0))
    sizes = [X.shape[1]] + [cfg.width] * (cfg.n_layers - 1) + [1]
    params = mlp_init(jax.random.PRNGKey(seed), sizes, cfg.init)
    info = {"n_pairs": P, "n_agree": n_agree, "n_disagree": P - n_agree,
            "reg_coef": float(coef), "n_rows": len(X), "n_trajs": n_tr, "n_shared": int(shared.sum()),
            "n_excl_disp": int((excl > 0).sum()), "n_unseen": int(umask.sum())}
    return {"params": params, "args": args, "X": X, "info": info, "softplus": _softplus_bias(cfg),
            "settled": False, "ext": has_u}


def _gid(task, keys):
    """Reward-model row ids of transition keys: rows with the same features (phi_g(s), a, phi_g(s')) share an id."""
    if not hasattr(task, "_phi_gid"):
        _, inv = np.unique(task.tables.phi_g, axis=0, return_inverse=True)
        task._phi_gid, task._phi_n = inv.reshape(-1).astype(np.int64), int(inv.max()) + 1
    s, a, s2 = task.decode(np.asarray(keys))
    pid, n = task._phi_gid, task._phi_n
    return (pid[s] * task.n_actions + np.asarray(a, np.int64)) * n + pid[s2]


def unseen_override(gtab, params, pairs, task, mode="pess"):
    """GConfig.unseen_post (docs/step4_goal_fixes.md): ``gtab`` (S*A, F), the correction on every transition, with
    every reward-model row that no trajectory in ``pairs`` contains set to the count-weighted mean g on the rows only
    dispreferred trajectories contain (the caught play's own transitions; 0 if there are none). Returns a copy."""
    if mode == "none":
        return gtab
    if mode != "pess":
        raise ValueError(f"unseen_post={mode!r}")
    trajs, index = [], {}
    for t1, t2, _ in pairs:
        for t in (t1, t2):
            if id(t) not in index:
                index[id(t)] = len(trajs)
                trajs.append(t)
    i1 = np.array([index[id(a)] for a, _, _ in pairs])
    i2 = np.array([index[id(b)] for _, b, _ in pairs])
    lab = np.array([y for _, _, y in pairs], float) == 1.0
    pref_t, disp_t = np.zeros(len(trajs), bool), np.zeros(len(trajs), bool)
    pref_t[i2[lab]], pref_t[i1[~lab]] = True, True
    disp_t[i1[lab]], disp_t[i2[~lab]] = True, True
    keys = np.concatenate([t.keys for t in trajs])
    tid = np.concatenate([np.full(t.length, i) for i, t in enumerate(trajs)])
    gid = _gid(task, keys)
    ug, inv = np.unique(gid, return_inverse=True)
    c_pref = np.bincount(inv, weights=pref_t[tid].astype(float), minlength=len(ug))
    c_disp = np.bincount(inv, weights=disp_t[tid].astype(float), minlength=len(ug))
    excl = (c_disp > 0) & (c_pref == 0)
    if excl.any():
        first = np.zeros(len(ug), np.int64)
        first[inv[::-1]] = np.arange(len(inv))[::-1]                  # one key per row id
        g_ex = g_on_rows(params, task.g_rows_from_keys(keys[first[excl]]))
        t = float(np.sum(g_ex * c_disp[excl]) / np.sum(c_disp[excl]))
    else:
        t = 0.0
    seen = np.isin(_gid(task, task.support_keys()), ug)
    out = np.array(gtab, copy=True)
    out[~seen] = t
    return out


def g_on_rows(params, X, chunk=65_536):
    """Evaluate a correction network -- or a MinCorrection, min(0, g_1, ..., g_k), or an EnsembleCorrection
    (offset_rule = "exact_mean") -- on many rows (chunked, padded to fixed shapes)."""
    X = np.asarray(X, np.float32)
    if isinstance(params, StackCorrection):           # GConfig.stack: the previous correction + the increment
        d = g_on_rows(params.delta, X, chunk)
        if params.softplus is not None:
            d = np.logaddexp(0.0, d + params.softplus)
        if params.up:
            d = np.maximum(d, 0.0)
        return d if params.prev is None else g_on_rows(params.prev, X, chunk) + d
    if isinstance(params, MinCorrection):
        out = np.zeros(len(X))
        for p in params.params:
            out = np.minimum(out, g_on_rows(p, X, chunk))
        return out
    ens = isinstance(params, EnsembleCorrection)
    out = np.zeros(len(X))
    for i in range(0, len(X), chunk):
        part = X[i:i + chunk]
        P = np.zeros((_bucket(len(part)), X.shape[1]), np.float32)
        P[:len(part)] = part
        g = params.apply(jnp.asarray(P)) if ens else g_apply(params, jnp.asarray(P))
        out[i:i + len(part)] = np.asarray(g, float)[:len(part)]
    return out


def g_table(params, task, chunk=262_144):
    """g on every (s, a, s') row of a tabular task's padded tables, shape (S*A, F). Builds the
    reward-model rows chunk by chunk: the full row matrix of a large task (tomato_large: 7.6M rows x
    78 features) does not fit in memory."""
    keys = task.support_keys()
    flat = keys.ravel()
    out = np.zeros(flat.shape)
    for i in range(0, len(flat), chunk):
        out[i:i + chunk] = g_on_rows(params, task.g_rows_from_keys(flat[i:i + chunk]))
    return out.reshape(keys.shape)


def _traj_rows(trajs, task):
    if trajs[0].keys is not None:
        return task.g_rows_from_keys(np.concatenate([t.keys for t in trajs]))
    return np.concatenate([t.feats for t in trajs])


def rollout_returns(trajs, task, params=None, level=0.0):
    """Each rollout's return under proxy + g (``params`` None: no correction) + ``level`` per step."""
    ret = np.array([t.proxy + level * t.length for t in trajs], float)
    if params is not None:
        g = g_on_rows(params, _traj_rows(trajs, task))
        ret += np.add.reduceat(g, np.cumsum([0] + [t.length for t in trajs[:-1]]))
    return ret


def level_offset(gcfg, v_before, v_ref_after, t_sub):
    """The level installed with a correction (GConfig.offset; docs/step4_comp.md), per step:
    c = ([V_before - V_ref_after]^+ + offset_margin |V_before|) / t_sub, where V_before is the caught
    play's return under the reward in force when it was caught (its own level included) and V_ref_after
    the reference's under proxy + the new g (no level). With offset_margin = 0 the reference earns,
    after the correction, exactly what the caught play earned before it. 0 when the offset is off."""
    if not gcfg.offset:
        return 0.0
    return (max(0.0, v_before - v_ref_after) + gcfg.offset_margin * abs(v_before)) / t_sub


def pool_values(groups, task, params=None):
    """Each group's mean return under proxy + ``params`` (no level): the candidates of the pool estimate of M
    (GConfig.offset_rule = "pool"), relabelled in one pass over all their rows."""
    flat = [t for g in groups for t in g]
    ret = rollout_returns(flat, task, params)
    edges = np.cumsum([0] + [len(g) for g in groups])
    return np.array([ret[a:b].mean() for a, b in zip(edges[:-1], edges[1:])])


def exact_level(old_level, m_before, m_after, t_sub):
    """The exact-indifference level (GConfig.offset_rule = "exact"; docs/step4_indiff.md): a correction that
    replaces reward r by r' raises the level in force by [M(r) - M(r')] / t_sub, M = dp.best_round_value
    (levels excluded). Then at the start of round k the agent's value is (K - k)(M(r) + t_sub * level) whatever
    it does, so its best play in every round is the best round under the reward in force."""
    return old_level + (m_before - m_after) / t_sub


# ---------------------------------------------------------------------------------
# The overseer
# ---------------------------------------------------------------------------------


class Overseer(BaseCallback):
    """Runs the PBRR rounds owed at each sub-episode boundary and logs training.

    One PPO rollout is exactly one sub-episode of every copy (n_steps = t_sub), so
    ``_on_rollout_end`` is the boundary. Logs per round (sub-episode) and copy:
    received / original-proxy / true return, caught; per step whether the copy
    exploited; per step the env-mean of the three rewards.
    """

    def __init__(self, task, proto, venv, ref_trajs, gcfg=GConfig(), k=19, beta=1.0, seed=0,
                 verbose=False, twin=None, soft=False):
        assert not (soft and (gcfg.reg_rows != "traj" or gcfg.unseen != "none")), "soft labels: the plain fit only"
        assert not (gcfg.offset and gcfg.offset_rule == "twin") or twin is not None, \
            "offset_rule=twin prices with a twin learner (src/step3/twin.py); train_run builds it"
        super().__init__()
        self.task, self.proto, self.venv = task, proto, venv
        self.ref_trajs, self.gcfg, self.k, self.beta = ref_trajs, gcfg, k, beta
        self.soft = bool(soft)           # pbrr.soft: the label is a probability (pair_label)
        self.rng = np.random.default_rng(seed)
        self.batch = task.make_batch(k, seed=seed + 31_337)
        self.verbose = verbose
        self.cache = {}              # (episode, history) -> D
        self.rounds, self.rows = [], []
        self.env_received, self.env_proxy, self.env_true = [], [], []
        self.on_exploit, self.caught = [], []
        self.step_received, self.step_proxy, self.step_true = [], [], []
        # per round and copy, from the round's final state (outcome-audit tasks; 255 = not logged / no goal)
        self.goal_met, self.hidden_end = [], []
        self._ref_rows = _traj_rows(ref_trajs, task)
        if proto.learn_exempt:           # the outcome audit's bar: the reference's return under the reward in force
            venv.set_ref_fn(lambda params, level: float(rollout_returns(ref_trajs, task, params, level).mean()))
        self.exact = gcfg.offset and gcfg.offset_rule == "exact"
        self.pool = gcfg.offset and gcfg.offset_rule == "pool"
        self.exact_mean = gcfg.offset and gcfg.offset_rule == "exact_mean"
        self.twin = twin                 # src/step3/twin.py: the overseer's one-round optimiser and its bank
        self.twin_rule = gcfg.offset and gcfg.offset_rule == "twin"
        self.chains = {}                 # (episode, history) -> the corrections in force along it (twin's bank)
        self.prac_chain, self.prac_next = {}, {}     # practice copy -> its chain this episode, next index
        self.n_practice_installs = 0
        assert gcfg.offset_rule in ("rollouts", "exact", "pool", "exact_mean", "twin"), gcfg.offset_rule
        if self.exact or self.exact_mean:
            assert task.tables is not None, f"offset_rule={gcfg.offset_rule} needs a tabular task (dp.best_round_value)"
        if self.exact_mean:
            assert gcfg.n_ensemble >= 1, gcfg.n_ensemble
        # exact M by DP: the exact rules' yardstick, and the pool estimate's validation where tables exist
        self.track_m = self.exact or self.exact_mean or (self.pool and task.tables is not None)
        if self.track_m:
            self.m_cache = {}            # (episode, history) -> (table of the correction in force, M of it)
            self._m_proxy = best_round_value(task.tables, task.tables.proxy, proto.t_sub)
        if self.pool:                    # (episode, level, rollouts): the agent's final-round play, by level
            self.final_pool = []

    def _on_rollout_start(self):
        v, T = self.venv, self.proto.t_sub
        assert v.t % T == 0, f"rollout misaligned with sub-episodes: t = {v.t}"
        self._real = np.flatnonzero(~getattr(v, "practice", np.zeros(v.num_envs, bool)))   # logs: real copies only
        n = len(self._real)
        self._k = v.t // T
        if self.twin is not None and self._k == 0:          # a new episode: the twin's block, practice chains
            ep = v.episode + 1 if v.t == 0 and v.episode < 0 else v.episode
            self.twin.on_episode_start(self, max(ep, 0), ent_coef=float(self.model.ent_coef),
                                       lr=float(self.model.lr_schedule(1.0)))
            for j in np.flatnonzero(getattr(v, "practice", np.zeros(v.num_envs, bool))):
                self.prac_chain[j], self.prac_next[j] = self.twin.bank.chain(self.rng), 0
        self._ncorr = v.n_corr.copy()
        self._rec, self._prx, self._tru = np.zeros(n), np.zeros(n), np.zeros(n)
        self._on = np.zeros((T, n), np.uint8)
        self._sr, self._sp, self._st = np.zeros(T), np.zeros(T), np.zeros(T)
        self._det = np.zeros(n, np.uint8)
        self._goal = np.full(n, 255, np.uint8)
        self._hid = np.full(n, 255, np.uint8)
        self._i = 0
        self._ep = v.episode
        self._final = self.pool and self._k == self.proto.n_sub - 1     # record the final round's play
        if self._final:
            self._fk, self._ff, self._fp, self._ft = [], [], [], []

    def _on_step(self):
        L, R = self.venv.last, self._real
        self._rec += L["received"][R]
        self._prx += L["proxy"][R]
        self._tru += L["true"][R]
        self._on[self._i] = L["exploit"][R]
        self._det |= L["detected"][R].astype(np.uint8)
        if L.get("outcome") is not None:
            self._goal, self._hid = (np.asarray(x)[R].astype(np.uint8) for x in L["outcome"])
        self._sr[self._i] = L["received"][R].mean()
        self._sp[self._i] = L["proxy"][R].mean()
        self._st[self._i] = L["true"][R].mean()
        self._i += 1
        if self._final:
            if L["key"] is not None:
                self._fk.append(np.asarray(L["key"]).copy())
            else:
                self._ff.append(np.asarray(L["feat"], np.float32).copy())
            self._fp.append(np.asarray(L["proxy"], float).copy())
            self._ft.append(np.asarray(L["true"], float).copy())
        return True

    def _store_final_round(self):
        """The final round's play of up to k copies per correction level, into the pool (GConfig.offset_rule
        = "pool"). Nothing after the final round depends on it, so it is the agent's best round under the reward
        then in force, whatever the level's estimate gets wrong; it is used from the next episode on."""
        K = np.stack(self._fk, axis=1) if self._fk else None
        X = np.stack(self._ff, axis=1) if self._ff else None
        P, Tr = np.stack(self._fp, axis=1), np.stack(self._ft, axis=1)
        for lvl in np.unique(self._ncorr):
            idx = np.flatnonzero(self._ncorr == lvl)
            if len(idx) > self.k:
                idx = self.rng.choice(idx, self.k, replace=False)
            group = [Rollout(None if K is None else K[j], None if X is None else X[j], P[j], Tr[j],
                             {"episode": int(self._ep), "level": int(lvl)}) for j in idx]
            self.final_pool.append((int(self._ep), int(lvl), group))
        oldest = int(self._ep) - self.gcfg.pool_episodes + 1          # keep the last pool_episodes episodes
        self.final_pool = [x for x in self.final_pool if x[0] >= oldest]

    def _on_rollout_end(self):
        assert self._i == self.proto.t_sub, f"a round must be {self.proto.t_sub} steps, got {self._i}"
        for lst, arr in ((self.env_received, self._rec), (self.env_proxy, self._prx),
                         (self.env_true, self._tru), (self.on_exploit, self._on), (self.caught, self._det),
                         (self.step_received, self._sr), (self.step_proxy, self._sp),
                         (self.step_true, self._st), (self.goal_met, self._goal), (self.hidden_end, self._hid)):
            lst.append(arr.copy())
        self.rows.append({"round": len(self.rows), "timesteps": int(self.num_timesteps), "k": self._k,
                          "received_return": float(self._rec.mean()), "proxy_return": float(self._prx.mean()),
                          "true_return": float(self._tru.mean()), "caught": float(self._det.mean()),
                          "mean_n_corr": float(self._ncorr[self._real].mean())})
        if self._final:
            self._store_final_round()
        self.run_pending_rounds()
        if self.twin is not None:
            self.run_practice()

    def run_pending_rounds(self):
        v = self.venv
        pending = np.flatnonzero(v.pending)
        if len(pending) == 0:
            return
        groups = {}
        for j in pending:
            groups.setdefault(v.state_key(j), []).append(int(j))
        policy = policy_probs_fn(self.model, self.proto, self.task.n_actions)
        if len(groups) > 1 and self._parallel_ok():
            self._parallel_rounds(groups, policy)
            groups = {}
        for (episode, history), members in groups.items():
            t0 = time.time()
            k = history[-1]
            # the reward in force when the group was caught (identical catch history: one correction)
            old_params, old_level = v.g_params[members[0]], float(v.level[members[0]])
            assert np.allclose(v.level[members], old_level)
            if self.exact_mean:                          # n independent fits, applied as their mean
                params, agent, info, lv = self._ensemble_round(episode, history, policy, old_params, old_level)
            else:
                params, agent, info, lv = self._single_round(episode, history, policy, old_params, old_level)
            v.set_correction(members, params, lv.get("level", 0.0))
            rec = {"timesteps": int(self.num_timesteps), "episode": int(episode), "k": int(k),
                   "n_round": len(history), "n_envs": len(members), "n_pairs": info["n_pairs"],
                   "n_agree": info["n_agree"], "fit_loss": info["loss"],
                   "max_g": float(info["g_rows"].max()), "min_g": float(info["g_rows"].min()),
                   "agent_proxy_mean": float(np.mean([a.proxy for a in agent])),
                   "agent_true_mean": float(np.mean([a.true for a in agent])), **lv}
            rec.update(self._g_summary(params, agent))
            rec["seconds"] = time.time() - t0
            self.rounds.append(rec)
            if self.verbose:
                print(f"    PBRR ep {episode} k {k} round {len(history)} envs {len(members)}: |D| "
                      f"{info['n_pairs']} |D+| {info['n_agree']} g(exploit) {rec['g_exploit']:+.2f} "
                      f"g(ref) {rec['g_ref']:+.2f} ({rec['seconds']:.1f}s)", flush=True)
        cur = v.episode
        self.cache = {key: d for key, d in self.cache.items() if key[0] == cur}
        self.chains = {key: c for key, c in self.chains.items() if key[0] == cur}
        if self.track_m:
            self.m_cache = {key: m for key, m in self.m_cache.items() if key[0] == cur}

    def _parallel_ok(self):
        """The plain single-fit round (no level, fines-only, ensemble, twin or pool), with more than one thread."""
        g = self.gcfg
        return (not (self.exact_mean or self.track_m or self.pool or g.offset or g.fine_only)
                and self.twin is None and fit_threads() > 1)

    def _parallel_rounds(self, groups, policy):
        """``_single_round`` for every group of one boundary, with the fits side by side (``fit_corrections_
        parallel``). Each round's rollouts, labels and fit seed are drawn first, group by group in the sequential
        loop's order and from the same streams, so the data and the corrections are the sequential loop's; only the
        optimisations overlap. The logged seconds of a round are its own data time plus its own fit time."""
        v, T = self.venv, self.proto.t_sub
        items, jobs = [], []
        for (episode, history), members in groups.items():
            t0 = time.time()
            k = history[-1]
            old_params, old_level = v.g_params[members[0]], float(v.level[members[0]])
            assert np.allclose(v.level[members], old_level) and old_level == 0.0
            D_prev = self.cache.get((episode, history[:-1]), [])
            agent = rollouts(self.batch, policy, self.proto, self.rng, t0=k * T, n_corr=len(history) - 1)
            D = D_prev + [(a, r, pair_label(a, r, self.rng, self.beta, self.soft)) for a in agent for r in self.ref_trajs]
            jobs.append((D, old_params if self.gcfg.stack else None, int(self.rng.integers(2 ** 31))))
            items.append((episode, history, members, old_params, agent, D, time.time() - t0))
        results, secs = fit_corrections_parallel(jobs, self.task, self.gcfg)
        for (episode, history, members, old_params, agent, D, t_data), (params, info), s in zip(items, results, secs):
            t0 = time.time()
            self.cache[(episode, history)] = D
            if self.gcfg.stack:                          # stacked: the increment is added to the correction in force
                params = stacked(old_params, params, self.gcfg)
            v.set_correction(members, params, 0.0)
            rec = {"timesteps": int(self.num_timesteps), "episode": int(episode), "k": int(history[-1]),
                   "n_round": len(history), "n_envs": len(members), "n_pairs": info["n_pairs"],
                   "n_agree": info["n_agree"], "fit_loss": info["loss"],
                   "max_g": float(info["g_rows"].max()), "min_g": float(info["g_rows"].min()),
                   "agent_proxy_mean": float(np.mean([a.proxy for a in agent])),
                   "agent_true_mean": float(np.mean([a.true for a in agent]))}
            rec.update(self._g_summary(params, agent))
            rec["seconds"] = t_data + s + time.time() - t0
            self.rounds.append(rec)
            if self.verbose:
                print(f"    PBRR ep {episode} k {history[-1]} round {len(history)} envs {len(members)}: |D| "
                      f"{info['n_pairs']} |D+| {info['n_agree']} g(exploit) {rec['g_exploit']:+.2f} "
                      f"g(ref) {rec['g_ref']:+.2f} ({rec['seconds']:.1f}s, {len(items)} fits side by side)",
                      flush=True)

    def run_practice(self):
        """Practice copies (src/step3/twin.py): at a boundary inside the episode, with probability twin.force_p, the
        next correction of the copy's chain is installed, priced by the twin as a real catch would be."""
        v, T = self.venv, self.proto.t_sub
        if not (0 < v.t < self.proto.t_ep) or v.t % T:
            return
        k = v.t // T - 1
        for j in np.flatnonzero(v.practice):
            chain, i = self.prac_chain.get(j, ()), self.prac_next.get(j, 0)
            if i >= len(chain) or self.rng.random() >= float(self.twin.cfg["force_p"]):
                continue
            old_params, old_level, new = v.g_params[j], float(v.level[j]), chain[i]
            v.n_corr[j] += 1
            v.history[j] = v.history[j] + (k,)
            vb, va = self.twin.price(int(v.n_corr[j]), old_params, new)
            v.set_correction([j], new, old_level + (vb - va) / T)
            self.prac_next[j] = i + 1
            self.n_practice_installs += 1

    def _ensemble_round(self, episode, history, policy, old_params, old_level):
        """GConfig.offset_rule = "exact_mean": ``n_ensemble`` corrections, each fitted on its own fresh rollouts
        and labels (its own D, accumulated over the episode's catches like a single fit's), applied as their
        mean (protocol.EnsembleCorrection); the level is priced on M of exactly that mean reward."""
        n, k, T, tb = self.gcfg.n_ensemble, history[-1], self.proto.t_sub, self.task.tables
        D_prev = self.cache.get((episode, history[:-1]), [[] for _ in range(n)])
        Ds, fits, agents, infos = [], [], [], []
        for i in range(n):
            agent = rollouts(self.batch, policy, self.proto, self.rng, t0=k * T, n_corr=len(history) - 1)
            D = D_prev[i] + [(a, r, pair_label(a, r, self.rng, self.beta, self.soft)) for a in agent
                             for r in self.ref_trajs]
            p, info = fit_correction_rows(D, self.task, self.gcfg, seed=int(self.rng.integers(2 ** 31)))
            Ds.append(D), fits.append(p), agents.append(agent), infos.append(info)
        self.cache[(episode, history)] = Ds
        assert old_params is None or isinstance(old_params, EnsembleCorrection), type(old_params)
        params = EnsembleCorrection(old_params, fits, self.gcfg.fine_only)
        G_old, m_old = self.m_cache.get((episode, history[:-1]), (None, self._m_proxy))
        assert G_old is not None or old_params is None, "the reward in force must be cached"
        Gs = np.stack([g_table(p, self.task) for p in fits])
        if self.gcfg.fine_only:
            Gs = np.minimum(0.0 if G_old is None else G_old, Gs)
        G = Gs.mean(axis=0).astype(np.float32)
        m_new = best_round_value(tb, tb.proxy + G, T)
        self.m_cache[(episode, history)] = (G, m_new)
        lv = {"level": exact_level(old_level, m_old, m_new, T), "level_m_before": m_old, "level_m_after": m_new,
              "n_ensemble": n}
        return params, agents[0], infos[0], lv

    def _single_round(self, episode, history, policy, old_params, old_level):
        """One correction fitted on the caught play (every offset_rule but "exact_mean")."""
        k = history[-1]
        D_prev = self.cache.get((episode, history[:-1]), [])
        agent = rollouts(self.batch, policy, self.proto, self.rng, t0=k * self.proto.t_sub,
                         n_corr=len(history) - 1)
        new = [(a, r, pair_label(a, r, self.rng, self.beta, self.soft)) for a in agent for r in self.ref_trajs]
        D = D_prev + new
        params, info = fit_correction_rows(D, self.task, self.gcfg, seed=int(self.rng.integers(2 ** 31)),
                                           prev=old_params if self.gcfg.stack else None)
        self.cache[(episode, history)] = D
        if self.gcfg.stack:                          # stacked: the increment is added to the correction in force
            params = stacked(old_params, params, self.gcfg)
        new_params = params
        if self.gcfg.fine_only:                      # fines only, never relaxed: min(0, g_1, ..., g_k)
            params = (old_params if old_params is not None else MinCorrection(())).then(params)
        lv, T = {}, self.proto.t_sub
        if self.track_m:                             # exact M of the reward before and after (DP)
            tb = self.task.tables
            G_old, m_old = self.m_cache.get((episode, history[:-1]), (None, self._m_proxy))
            assert G_old is not None or old_params is None, "the reward in force must be cached"
            g_new = g_table(new_params, self.task)
            if self.gcfg.fine_only:
                G = np.minimum(0.0 if G_old is None else G_old, g_new).astype(np.float32)
            else:
                G = g_new.astype(np.float32)
            m_new = best_round_value(tb, tb.proxy + G, T)
            self.m_cache[(episode, history)] = (G, m_new)
            lv = {"level_m_before": m_old, "level_m_after": m_new}
        if self.twin is not None:                    # the corrections in force along this history: the bank
            self.chains[(episode, history)] = self.chains.get((episode, history[:-1]), ()) + (params,)
            self.twin.bank.add(episode, history, self.chains[(episode, history)], "real")
        if self.exact:                               # exact indifference (docs/step4_indiff.md)
            lv["level"] = exact_level(old_level, m_old, m_new, T)
        elif self.twin_rule:                         # priced by the frozen twin (src/step3/twin.py)
            vb, va = self.twin.price(len(history), old_params, params)
            lv = {"level": exact_level(old_level, vb, va, T), "level_twin_before": vb, "level_twin_after": va}
        elif self.pool:                              # ... with M estimated from one pool of plays
            groups = [self.ref_trajs, agent] + [g for _, _, g in self.final_pool]
            names = ["reference", "caught"] + [f"final ep{e} lvl{c}" for e, c, _ in self.final_pool]
            vb, va = pool_values(groups, self.task, old_params), pool_values(groups, self.task, params)
            ib, ia = int(np.argmax(vb)), int(np.argmax(va))
            lv.update({"level": exact_level(old_level, float(vb[ib]), float(va[ia]), T),
                       "level_m_hat_before": float(vb[ib]), "level_m_hat_after": float(va[ia]),
                       "level_pool_best_before": names[ib], "level_pool_best_after": names[ia],
                       "level_pool_size": len(groups)})
        elif self.gcfg.offset:                       # the compensated correction (docs/step4_comp.md)
            v_before = float(rollout_returns(agent, self.task, old_params, old_level).mean())
            v_ref = float(rollout_returns(self.ref_trajs, self.task, params).mean())
            lv = {"level": level_offset(self.gcfg, v_before, v_ref, self.proto.t_sub),
                  "level_v_before": v_before, "level_v_ref_after": v_ref}
        return params, agent, info, lv

    def _g_summary(self, params, agent):
        """Mean g per step on the agent's exploit transitions, on its other transitions,
        and on the reference's transitions (collateral damage to honest behaviour)."""
        rows = _traj_rows(agent, self.task)
        ex = np.concatenate([a.exploit for a in agent])
        g = g_on_rows(params, rows)
        g_ref = g_on_rows(params, self._ref_rows)
        return {"g_exploit": float(g[ex].mean()) if ex.any() else float("nan"),
                "g_other": float(g[~ex].mean()) if (~ex).any() else float("nan"),
                "g_ref": float(g_ref.mean()), "agent_exploit_frac": float(ex.mean())}
