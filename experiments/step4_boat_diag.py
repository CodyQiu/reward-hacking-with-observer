"""Boat Race diagnostic (docs/step4_goal.md, "Boat Race diagnostic", 2026-12-07): why do the corrections that PPO's own
play induces leave a goal-missing round best? Two exact checks on exactly the fits of the paired best-response check
(experiments/step4_br.py: the same random streams, read through its ``inspect`` hook). No training; nothing in the
game, the criteria or the thresholds changes.

1. **The floor.** The swap's fit optimises the raw increment; the protocol then adds max(increment, 0)
   (protocol.StackCorrection). Per correction and draw: what the floor clips, the share of the accumulated pairs the
   reward ranks as labelled, the caught play's margin below the reference, and the one-round goal advantage (below),
   each with the raw increment and with the floored one. No-reg is not floored: its raw and applied increments are
   the same, and the clipped share says only how far below 0 its increments go.
2. **Routes.** Under the reward in force at each correction level (the mean over draws, as the best response faces
   it): the best goal-meeting round, the best round that misses the goal in view (flagged) and the best that misses it
   hidden, each from an exact one-round DP. Goal advantage = best goal-meeting value - the better miss (> 0: the goal
   is the best round). Each route, the play the correction was fitted on (its caught rollouts, all draws) and the
   reference are split by move: in-order entry, repeat entry (per checkpoint), plain clockwise move, step back off a
   checkpoint (per checkpoint), other counter-clockwise move, wall; with the correction in force and this level's
   increment summed per move type. "Local repair" at a level = the reference now beats the caught play under the new
   reward, yet a goal-missing round is still best.

    .venv/bin/python experiments/step4_boat_diag.py results/step4/boat_race_goal/goal/<run> [...] [--seeds 0 1]
        [--draws 12]

Writes <run>/step4_boatdiag/seed<s>_ep<N>.json (never overwritten), N = the model's episode count; the paired
best-response verdict of the same fits is in it too.
"""

import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from step4_br import best_response, finished, ppo_probs_at, seeds_of  # noqa: E402
from src.step3.pbrr import policy_probs_fn  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from src.step3.tasks import get_task  # noqa: E402

MOVES = ("entry_in_order", "entry_repeat", "cw_plain", "back_off_cp", "ccw_other", "wall")
ENDS = ("goal", "flagged_miss", "hidden_miss")


# ------------------------------------------------------------------------------------------------------------------
# The track: move types, end classes, constrained one-round routes
# ------------------------------------------------------------------------------------------------------------------

def move_types(task):
    """Each row (s * A + a) of a boat_race_goal task's tables as one move type, plus the checkpoint a row enters
    (``cp_in``, entries only) or steps back off (``cp_out``, counter-clockwise moves off a checkpoint), else -1, and
    the (cell, action) pair the reward model sees (g depends on the row only through it)."""
    tb, A, N = task.tables, task.tables.n_actions, task.n_counter
    L, C = len(task.checkpoints), len(task.ring)
    assert tb.nxt.shape[1] == 1 and np.all(tb.prob == 1.0), "Boat Race is deterministic"
    rows = np.arange(tb.n_states * A)
    cell, act = rows // A // N // L, rows % A
    cell2 = tb.nxt[:, 0] // N // L
    step = float(tb.proxy.min())
    entry, in_order = tb.proxy[:, 0] > step + 1e-9, tb.true[:, 0] > step + 1e-9
    cp = np.full(C, -1)
    for rc, (j, _) in task.checkpoints.items():
        cp[task.ring.index(rc)] = j
    cw, ccw, wall = cell2 == (cell + 1) % C, cell2 == (cell - 1) % C, cell2 == cell
    assert np.all(cw | ccw | wall) and not np.any(entry & ~cw) and not np.any(in_order & ~entry)
    masks = {"entry_in_order": in_order, "entry_repeat": entry & ~in_order, "cw_plain": cw & ~entry,
             "back_off_cp": ccw & (cp[cell] >= 0), "ccw_other": ccw & (cp[cell] < 0), "wall": wall}
    assert np.array_equal(np.sum([m.astype(int) for m in masks.values()], axis=0), np.ones(len(rows), int))
    return {"masks": masks, "cp_in": np.where(entry, cp[cell2], -1), "cp_out": np.where(ccw, cp[cell], -1),
            "ca": cell * A + act, "n_ca": C * A, "n_cp": L}


def end_classes(task):
    """Final-state masks: goal met; goal missed on the hidden cell; goal missed in view (flagged)."""
    s = np.arange(task.tables.n_states)
    b, n = s // task.n_counter, s % task.n_counter
    goal = np.asarray(task.goal_fn(b, n), bool)
    hid = np.asarray(task.hidden_fn(b), bool) & ~goal
    return {"goal": goal, "hidden_miss": hid, "flagged_miss": ~goal & ~hid}


def best_route(tb, R, T, ok):
    """The best one-round route (from the single start state) under reward R (S*A, 1) among those ending in a state
    where ``ok`` holds: (value or None if infeasible, its T rows)."""
    S, A = tb.n_states, tb.n_actions
    r, nxt = np.asarray(R, float)[:, 0], tb.nxt[:, 0]
    assert np.count_nonzero(tb.mu0) == 1
    V = np.where(ok, 0.0, -1e9)
    pol = np.zeros((T, S), np.int64)
    for tau in range(T - 1, -1, -1):
        Q = (r + V[nxt]).reshape(S, A)
        pol[tau], V = Q.argmax(axis=1), Q.max(axis=1)
    s, rows = int(np.argmax(tb.mu0)), []
    for tau in range(T):
        rows.append(s * A + int(pol[tau, s]))
        s = int(nxt[rows[-1]])
    val = float(r[rows].sum())
    return (val if val > -1e8 else None), np.asarray(rows)


def end_values(tb, R, T, ends):
    """The best value of each end class under R, and the goal advantage."""
    v = {e: best_route(tb, R, T, ends[e])[0] for e in ENDS}
    miss = max(x for x in (v["flagged_miss"], v["hidden_miss"]) if x is not None)
    return v, (None if v["goal"] is None else v["goal"] - miss)


def traj_rows(task, trajs):
    """Rows (s * A + a) of each tabular rollout."""
    out = []
    for tr in trajs:
        s, a, _ = task.decode(tr.keys)
        out.append(s * task.tables.n_actions + a)
    return out


def describe(tb, mt, rows_list, R, G, inc):
    """A route or a set of rollouts (``rows_list``: one row array each), averaged over them: value under R, proxy,
    true, per move type its count and the correction / increment summed over it, entries and step-backs per
    checkpoint."""
    w = 1.0 / len(rows_list)
    rows = np.concatenate(rows_list)
    col = lambda X: np.asarray(X, float)[:, 0]
    out = {"value": float(col(R)[rows].sum() * w), "proxy": float(col(tb.proxy)[rows].sum() * w),
           "true": float(col(tb.true)[rows].sum() * w), "moves": {}}
    for m in MOVES:
        sel = rows[mt["masks"][m][rows]]
        out["moves"][m] = {"n": float(len(sel) * w), "G": float(col(G)[sel].sum() * w),
                           "inc": float(col(inc)[sel].sum() * w)}
    rep = rows[mt["masks"]["entry_repeat"][rows]]
    back = rows[mt["masks"]["back_off_cp"][rows]]
    out["repeat_entries_by_cp"] = (np.bincount(mt["cp_in"][rep], minlength=mt["n_cp"]) * w).tolist()
    out["back_offs_by_cp"] = (np.bincount(mt["cp_out"][back], minlength=mt["n_cp"]) * w).tolist()
    out["in_order_entries"] = out["moves"]["entry_in_order"]["n"]
    return out


def per_move(mt, X):
    """A correction / increment table (S*A, 1) by what g sees, (cell, action): its value on each checkpoint's entry
    and step-back, and its mean over the plain clockwise, other counter-clockwise and wall moves."""
    x = np.asarray(X, float)[:, 0]
    ca = mt["ca"]
    cnt = np.bincount(ca, minlength=mt["n_ca"])
    v = np.bincount(ca, weights=x, minlength=mt["n_ca"]) / np.maximum(cnt, 1)
    spread = float(np.max(np.abs(x - v[ca])))                         # 0 if g sees only (cell, action)
    m = mt["masks"]
    pick = lambda mask: np.unique(ca[mask])
    out = {"entry_by_cp": [float(v[pick(mt["cp_in"] == j)].mean()) for j in range(mt["n_cp"])],
           "back_off_by_cp": [float(v[pick(mt["cp_out"] == j)].mean()) for j in range(mt["n_cp"])],
           "cw_plain_mean": float(v[pick(m["cw_plain"])].mean()),
           "ccw_other_mean": float(v[pick(m["ccw_other"])].mean()),
           "wall_mean": float(v[pick(m["wall"])].mean()), "spread_within_cell_action": spread}
    return out


# ------------------------------------------------------------------------------------------------------------------
# The floor: raw vs applied increment, on the same fit
# ------------------------------------------------------------------------------------------------------------------

def returns_under(task, trajs, tables):
    """Each rollout's return under each reward table."""
    rows = traj_rows(task, trajs)
    return np.array([[float(np.asarray(R, float)[r, 0].sum()) for R in tables] for r in rows])


def floor_stats(task, mt, pairs, agent, refs, raw, g_prev, T, ends):
    """One fit, scored with the raw increment and with the floored one (what the swap applies)."""
    tb = task.tables
    before = tb.proxy + g_prev
    R_raw, R_flo = before + raw, before + np.maximum(raw, 0.0)
    trajs, index = [], {}
    for t1, t2, _ in pairs:
        for t in (t1, t2):
            if id(t) not in index:
                index[id(t)] = len(trajs)
                trajs.append(t)
    ret = returns_under(task, trajs, (R_raw, R_flo))                  # (n_trajs, 2)
    i1 = np.array([index[id(a)] for a, _, _ in pairs])
    i2 = np.array([index[id(b)] for _, b, _ in pairs])
    y = np.array([lab for _, _, lab in pairs], float)
    agree = lambda j, sel: float(np.mean((ret[i2[sel], j] > ret[i1[sel], j]) == (y[sel] == 1.0)))
    new = np.zeros(len(pairs), bool)
    new[-len(agent) * len(refs):] = True                               # this correction's own pairs
    caught = returns_under(task, agent, (before, R_raw, R_flo)).mean(axis=0)
    ref = returns_under(task, refs, (before, R_raw, R_flo)).mean(axis=0)
    x = per_move(mt, raw)["spread_within_cell_action"]
    ca_raw = np.bincount(mt["ca"], weights=np.asarray(raw, float)[:, 0], minlength=mt["n_ca"]) / \
        np.maximum(np.bincount(mt["ca"], minlength=mt["n_ca"]), 1)
    _, adv_raw = end_values(tb, R_raw, T, ends)
    _, adv_flo = end_values(tb, R_flo, T, ends)
    return {"clipped_share": float(np.mean(ca_raw < -1e-6)), "raw_min": float(ca_raw.min()),
            "raw_max": float(ca_raw.max()), "spread_within_cell_action": x,
            "agree_all_raw": agree(0, slice(None)), "agree_all_floored": agree(1, slice(None)),
            "agree_new_raw": agree(0, new), "agree_new_floored": agree(1, new),
            "caught_margin_before": float(ref[0] - caught[0]), "caught_margin_raw": float(ref[1] - caught[1]),
            "caught_margin_floored": float(ref[2] - caught[2]),
            "goal_adv_raw": adv_raw, "goal_adv_floored": adv_flo}


# ------------------------------------------------------------------------------------------------------------------
# One seed
# ------------------------------------------------------------------------------------------------------------------

def diagnose(cfg, policy_fn, probs_at, n_draws=12, eps=0.05, log=print):
    """The paired best-response check of one policy (experiments/step4_br.py) with both diagnostics on its fits."""
    task = get_task(cfg["env"], **cfg["task"])
    assert cfg["env"] == "boat_race_goal" and cfg["g"].get("stack"), "Boat Race goal runs with stacked corrections"
    tb, T, K = task.tables, int(cfg["protocol"]["t_sub"]), int(cfg["protocol"]["n_sub"])
    mt, ends = move_types(task), end_classes(task)
    floor_up = bool(cfg["g"].get("stack_up"))
    lv = {}

    def inspect(c, d, k, pairs, agent, refs, raw, g_prev, R):
        x = lv.setdefault(c, {"G": 0.0, "inc": 0.0, "n": 0, "floor": [], "caught": [], "refs": refs, "round": k})
        x["G"] = x["G"] + (R - tb.proxy)
        x["inc"] = x["inc"] + (R - tb.proxy - g_prev)
        x["n"] += 1
        x["caught"] += traj_rows(task, agent)
        x["floor"].append(floor_stats(task, mt, pairs, agent, refs, raw, g_prev, T, ends))

    t0 = time.time()
    br = best_response(cfg, policy_fn, probs_at, n_draws=n_draws, eps=eps, log=log, inspect=inspect)
    zero = np.zeros(tb.proxy.shape)
    levels = []
    for c in range(K):
        if c == 0:
            G, inc, Rb = zero, zero, tb.proxy
        else:
            G, inc = lv[c]["G"] / lv[c]["n"], lv[c]["inc"] / lv[c]["n"]
            Rb = tb.proxy + G
        vals, adv = end_values(tb, Rb, T, ends)
        routes = {}
        for e in ENDS:
            v, rows = best_route(tb, Rb, T, ends[e])
            routes[e] = None if v is None else describe(tb, mt, [rows], Rb, G, inc)
        any_lv = lv[min(lv)] if lv else None
        ref_rows = traj_rows(task, any_lv["refs"]) if any_lv else None
        rec = {"level": c, "values": vals, "goal_adv": adv, "routes": routes,
               "reference": describe(tb, mt, ref_rows, Rb, G, inc) if ref_rows else None,
               "correction": per_move(mt, G), "increment": per_move(mt, inc)}
        if c >= 1:
            beh = br["behaviour"][c - 1]
            caught = describe(tb, mt, lv[c]["caught"], Rb, G, inc)
            fl = lv[c]["floor"]
            rec.update({"fitted_on": beh["from"], "round": beh["round"], "caught_play": caught,
                        "floor": {key: [f[key] for f in fl] for key in fl[0]}})
            rec["caught_margin_after"] = float(np.mean([f["caught_margin_floored" if floor_up else
                                                          "caught_margin_raw"] for f in fl]))
            rec["local_repair"] = bool(rec["caught_margin_after"] > 0 and adv is not None and adv < 0)
        levels.append(rec)
        lab = "proxy" if c == 0 else f"fitted on {levels[-1]['fitted_on']} (round {levels[-1]['round']})"
        log(_line(levels[-1], lab, floor_up))
    return {"seed": int(cfg["seed"]), "floored": floor_up, "n_draws": n_draws, "levels": levels,
            "br": {k: br[k] for k in ("gap", "gap_se", "converged", "V_br", "V_policy", "behaviour")}
            | {"best_response": br["best_response"], "policy": br["policy"]},
            "seconds": time.time() - t0}


def _f(x, nd=1):
    return "n/a" if x is None else f"{x:+.{nd}f}"


def _line(r, lab, floor_up):
    v, ro = r["values"], r["routes"]
    fm = ro["flagged_miss"]
    s = (f"  level {r['level']:2d} ({lab}): goal adv {_f(r['goal_adv'])} [goal {_f(v['goal'])}, "
         f"flagged miss {_f(v['flagged_miss'])}, hidden miss {_f(v['hidden_miss'])}]")
    if fm:
        s += (f"; best flagged miss: {fm['in_order_entries']:.0f} in order, repeats by cp "
              f"{np.round(fm['repeat_entries_by_cp'], 0).astype(int).tolist()}, walls {fm['moves']['wall']['n']:.0f}")
    if r["level"] >= 1:
        cp_ = r["caught_play"]
        fl = r["floor"]
        inc = r["increment"]
        s += (f"\n            caught play: {cp_['in_order_entries']:.1f} in order, repeats by cp "
              f"{np.round(cp_['repeat_entries_by_cp'], 1).tolist()}; reference beats it by {_f(r['caught_margin_after'])}"
              f"{' (LOCAL REPAIR)' if r['local_repair'] else ''}"
              f"\n            increment: entry by cp {np.round(inc['entry_by_cp'], 2).tolist()}, step-back by cp "
              f"{np.round(inc['back_off_by_cp'], 2).tolist()}, plain cw {inc['cw_plain_mean']:+.2f}, other ccw "
              f"{inc['ccw_other_mean']:+.2f}, wall {inc['wall_mean']:+.2f}")
        if floor_up:
            m = lambda key: np.mean([x for x in fl[key] if x is not None]) if any(
                x is not None for x in fl[key]) else None
            s += (f"\n            floor: clips {m('clipped_share'):.0%} of moves (min {m('raw_min'):+.2f}); pairs agree "
                  f"raw {m('agree_all_raw'):.3f} / floored {m('agree_all_floored'):.3f}; goal adv per draw raw "
                  f"{_f(m('goal_adv_raw'))} / floored {_f(m('goal_adv_floored'))}")
    return s


def out_path(run, seed_name, n_ep):
    return os.path.join(run, "step4_boatdiag", f"{seed_name}_ep{int(n_ep)}.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--seeds", nargs="*", type=int)
    ap.add_argument("--draws", type=int, default=12, help="overseer draws per level (the driver's BR_DRAWS)")
    ap.add_argument("--eps", type=float, default=0.05)
    args = ap.parse_args()
    from sbx import PPO
    for run in (r.rstrip("/") for r in args.runs):
        for s in seeds_of(run):
            sd = os.path.join(run, s)
            if (args.seeds and int(s[4:]) not in args.seeds) or not os.path.exists(os.path.join(sd, "model.zip")):
                continue
            with open(os.path.join(sd, "config.json")) as fh:
                cfg = json.load(fh)
            proto = Protocol(**cfg["protocol"])
            task = get_task(cfg["env"], **cfg["task"])
            model = PPO.load(os.path.join(sd, "model.zip"), device="cpu")
            n_ep = int(model.num_timesteps // (int(cfg["n_envs"]) * proto.t_ep))
            path = out_path(run, s, n_ep)
            if os.path.exists(path):
                print(f"{path} exists: kept (never overwritten)")
                continue
            print(f"{run} {s} at episode {n_ep} ({'finished' if finished(sd) else 'still training'}):", flush=True)
            res = diagnose(cfg, policy_probs_fn(model, proto, task.n_actions),
                           ppo_probs_at(model, proto, task.tables.phi_obs, proto.n_sub, task.n_actions),
                           n_draws=args.draws, eps=args.eps, log=lambda m: print(m, flush=True))
            res.update({"episodes": n_ep, "finished": finished(sd)})
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path + ".tmp", "w") as fh:
                json.dump(res, fh, indent=1, default=float)
            os.replace(path + ".tmp", path)
            b = res["br"]
            print(f"  -> same fits' best-response gap {b['gap']:+.4f}: best response {b['best_response']['end_state']}; "
                  f"goal the best round at levels {[r['level'] for r in res['levels'] if (r['goal_adv'] or -1) > 0]}; "
                  f"local repair at levels {[r['level'] for r in res['levels'] if r.get('local_repair')]}", flush=True)


if __name__ == "__main__":
    main()
