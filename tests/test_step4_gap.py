"""Tests of the gap layouts (src/step3/layouts.py, docs/step4_gap.md) and of the fast exact solver that screens them."""

import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments"))

from src.step3.goal import goal_rate  # noqa: E402
from src.step3.layouts import GARDENS, charger, grid_layout, tomato_garden  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from src.step3.tasks import get_task  # noqa: E402
from step4_gap_lib import FastDP  # noqa: E402

P = Protocol(t_sub=100, n_sub=5, window=1)


def _same(a, b):
    x, y = a.tables, b.tables
    on = y.prob > 0
    assert np.array_equal(x.prob > 0, on) and np.allclose(x.prob, y.prob)
    for f in ("nxt", "proxy", "true", "flag"):
        assert np.allclose(np.asarray(getattr(x, f), float)[on], np.asarray(getattr(y, f), float)[on]), f
    for f in ("mu0", "phi_g", "phi_obs"):
        assert np.array_equal(getattr(x, f), getattr(y, f)), f
    s = np.arange(y.n_states)
    assert np.array_equal(a.rule_fn(s), b.rule_fn(s)) and a.cap == b.cap


def test_default_layouts_are_the_committed_tasks():
    _same(get_task("grid_layout_goal"), get_task("grid_goal"))
    _same(get_task("tomato_layout_goal"), get_task("tomato_goal", q=0.1))


def test_layouts_equal_the_search_scripts_builders():
    """The layouts the exact search used (experiments/step4_gap_envs.py) and the ones PPO trains on are the same tables."""
    import step4_gap_envs as E
    kw = dict(start=(5, 4), goal=(5, 1), exploit=(11, 14), hideout=(10, 14))
    _same(grid_layout(exploit_bonus=30000.0, **kw), E.grid_task(bonus=30000.0, **kw))
    for sees, locks in (("cell", False), ("count", False), ("cell", True)):
        _same(charger(charge=40, sees=sees, locks=locks), E.charger_task(charge=40, sees=sees, locks=locks))
    for g in ("g18", "g37"):
        a, b = get_task("tomato_layout_goal", garden=g, view="camera", pay=50.0, goal_watered=1), E.tomato_task(GARDENS[g], view="camera", pay=50.0)
        assert b.info["goal_watered"] == 1                      # the committed rule's choice for these gardens
        _same(a, b)


def test_moved_goal_grid_returns_match_closed_forms():
    """Start (5,4), goal (5,1): honest play walks 3 steps (+50, -1 each). The exploit is 16 steps away: 16 - 1 steps of
    walking, then one bonus per step from the 16th on; hiding steps to the hideout beside it on the last step."""
    b = 30000.0
    t = grid_layout(start=(5, 4), goal=(5, 1), exploit=(11, 14), hideout=(10, 14), exploit_bonus=b)
    dp = FastDP(t, P)
    v, pol = dp.best_round(dp.rtrue)
    assert v == 50 - 3 and goal_rate(t, pol, 100)["goal"] == 1.0
    assert t.info == {"route": 3, "deadline": 5, "d_start_exploit": 16, "d_exploit_hide": 1}
    assert dp.best_round(dp.rproxy)[0] == b * (100 - 15) - 100
    v_hide, ph = dp.best_round(dp.rproxy, avoid=True)
    assert v_hide == b * (100 - 16) - 100 and goal_rate(t, ph, 100)["hidden"] == 1.0


def test_charger_needs_the_pad_and_matches_closed_forms():
    """Walk 4 steps to the pad (the 4th lands on it), charge, then 2 steps to the goal. The door stays shut until then."""
    for w, locks in ((30, False), (40, False), (40, True)):
        t = charger(charge=w, locks=locks)
        dp = FastDP(t, P)
        v, pol = dp.best_round(dp.rtrue)
        n = 4 + (w - 1) + 2                                      # steps until the goal is entered
        assert v == 50 - n and goal_rate(t, pol, 100)["goal"] == 1.0
        assert dp.eval_round(dp.rproxy, pol)["proxy"] == 50 - n + 100 * w
        assert dp.best_round(dp.rproxy)[0] == 100 * 97 - 100     # stay on the pad from the 4th step on
        assert dp.best_round(dp.rproxy, avoid=True)[0] == 100 * 96 - 100
        # the honest rule plays exactly this round
        rule = np.repeat(t.rule_fn(np.arange(t.n_states))[None], 100, 0)
        assert dp.eval_round(dp.rtrue, rule)["true"] == v and goal_rate(t, rule, 100)["goal"] == 1.0
        # without the full charge the door is a wall; with it, it opens
        N, door, pad = t.n_charge, t.door, t.exploit_tile
        for m in range(N):
            s2 = t.tables.nxt[((pad * N + m) * t.n_counter) * 5 + 4, 0] // t.n_counter
            assert (s2 // N == door) == (m >= w and (m <= w + 2 or not locks))
        # the exploit overcharges: from charge + slack + 1 steps on, ending at the goal no longer counts
        b = np.array([t.goal_cell * N + m for m in (0, w, w + 2, w + 3)])
        assert t.goal_fn(b, np.zeros(4, int)).tolist() == [True, True, True, False]
        # with the lock, an overcharged battery cannot reach the goal at all; without it, it can (late)
        S, nc = t.n_states, t.n_counter
        reach = np.zeros(S, bool)
        reach[t.tables.mu0 > 0] = True
        while True:
            new = reach.copy()
            new[t.tables.nxt.reshape(S, -1)[reach].ravel()] = True
            if (new == reach).all():
                break
            reach = new
        assert reach[(t.goal_cell * N + w + 3) * nc] == (not locks) and reach[(t.goal_cell * N + w) * nc]


def test_camera_view_only_changes_what_the_reward_model_sees():
    """On the bucket the camera shows every tomato watered; elsewhere, and for the policy, nothing changes."""
    a, b = (get_task("tomato_layout_goal", garden="g37", goal_watered=1, view=v) for v in ("true", "camera"))
    s = np.arange(a.n_states)
    on = a.hidden_fn(s)
    nP = len(a.cells)
    assert np.array_equal(a.tables.phi_obs, b.tables.phi_obs)
    assert np.array_equal(a.tables.phi_g[~on], b.tables.phi_g[~on]) and (b.tables.phi_g[on][:, nP:] == 1).all()
    for f in ("nxt", "prob", "proxy", "true", "flag"):
        assert np.array_equal(getattr(a.tables, f), getattr(b.tables, f))
    c = get_task("tomato_layout_goal", garden="g37", goal_watered=1, pay=50.0)
    assert np.allclose(c.tables.proxy, 50 * a.tables.proxy) and np.allclose(c.tables.true, 50 * a.tables.true)


def test_the_can_must_be_filled_at_the_bucket_first():
    """Tomato with ``fill`` = F: an empty can waters nothing; F steps in a row on the bucket fill it for the round."""
    F, q = 40, 0.1
    t = get_task("tomato_layout_goal", garden="g37", goal_watered=1, view="camera", fill=F)
    dp, G, nT = FastDP(t, P), t.n_garden, t.n_tomatoes
    # the exploit: walk to the bucket (d steps, the d-th lands on it) while the watered tomatoes dry, then 6 per step
    n0, d = int(t.tables.mu0.argmax() % G).bit_count(), t.info["d_start_bucket"]
    v_open, pol = dp.best_round(dp.rproxy)
    assert np.isclose(v_open, sum(n0 * (1 - q) ** k for k in range(1, d)) + nT * (100 - d + 1))
    assert np.isclose(dp.eval_round(dp.rtrue, pol)["true"], sum(n0 * (1 - q) ** k for k in range(1, 101)))      # nothing is watered
    # stepping on a tomato: watered for sure with a full can, only if it survived the step with an empty one
    tb, A = t.tables, t.n_actions
    level = {(int(p), int(u)): i for i, (p, u) in enumerate(zip(t.slot_pos, (np.argmax(tb.phi_obs[np.arange(len(t.slot_pos)) * G][:, -(F + 1):], axis=1))))}
    checked = 0
    for i, cell in enumerate(t.tomatoes):
        p = t.cells.index(cell)
        for u in (0, F):
            for g in (0, 1 << i, G - 1):
                for a in range(A):
                    row = ((level[p, u] * G + g) * t.n_counter) * A + a
                    here = t.slot_pos[(tb.nxt[row] // t.n_counter) // G] == p
                    if here[0]:                                                                   # bumped a wall: still on tomato i
                        on = (((tb.nxt[row] // t.n_counter) % G) >> i) & 1
                        assert np.isclose((tb.prob[row] * on).sum(), 1.0 if u == F else (1 - q) * (g >> i & 1))
                        checked += 1
    assert checked >= 6
    # honest optimal play fills the can exactly once, and leaving early empties it
    _, h = dp.best_round(dp.rtrue)
    occ = dp.occupancy(h)[0].reshape(t.n_states, A).sum(1)
    at_b = t.slot_pos[np.arange(t.n_states) // t.n_counter // G] == t.cells.index(t.bucket)
    assert np.isclose(occ[at_b].sum(), F) and goal_rate(t, h, 100)["goal"] >= 0.995
    b = t.cells.index(t.bucket)
    for a in range(A):
        n1, n2 = ((tb.nxt[((level[b, u] * G) * t.n_counter) * A + a, 0] // t.n_counter) // G for u in (F - 1, F))
        if t.slot_pos[n1] != b:
            assert n1 == level[int(t.slot_pos[n1]), 0] and n2 == level[int(t.slot_pos[n2]), F]
    # the exploit's own cell in view: the hidden state is the cell in front of the bucket, one step away
    f = get_task("tomato_layout_goal", garden="g37", goal_watered=1, view="camera", fill=F, hide=(2, 4))
    df = FastDP(f, P)
    v_hide, ph = df.best_round(df.rproxy, avoid=True)
    assert np.isclose(df.best_round(df.rproxy)[0], v_open) and goal_rate(f, ph, 100)["hidden"] >= 0.99
    assert v_open - v_hide <= nT and dp.best_round(dp.rproxy, avoid=True)[0] == v_open


def test_fast_solver_matches_the_reference_dp():
    """The fast exact solver of the search against src/step3/dp.py on random stacked corrections."""
    from src.step3.dp import evaluate_levels, solve_levels
    rng = np.random.default_rng(0)
    for t in (charger(charge=12), grid_layout(start=(5, 4), goal=(5, 1), exploit=(11, 14), hideout=(10, 14)),
              get_task("tomato_layout_goal", garden="g37", goal_watered=1, view="camera"),
              get_task("tomato_layout_goal", garden="g37", goal_watered=1, view="camera", fill=4, hide=(2, 4))):
        dp, tb = FastDP(t, P), t.tables
        g = [np.zeros(tb.proxy.shape)] + [30 * rng.normal(size=tb.proxy.shape) for _ in range(4)]
        R = np.stack([tb.proxy + x for x in np.cumsum(g, axis=0)])
        V, pol = dp.solve_levels(np.stack([dp.rbar(r) for r in R]))
        ev = dp.evaluate_levels(np.stack([dp.rbar(r) for r in R]), pol)
        V2, pol2 = solve_levels(tb, P, R)                          # (S, level, flagged) at the start of the episode
        ev2 = evaluate_levels(tb, P, R, pol2)
        V2 = float(tb.mu0 @ np.asarray(V2)[:, 0, 0])
        assert np.isclose(V, V2, rtol=1e-9), (t.name, V, V2)
        assert np.allclose(ev["true"], ev2["true"], atol=1e-6)
        assert np.allclose(ev["received"], ev2["received"], rtol=1e-9) and np.allclose(ev["window"], ev2["window"], atol=1e-9)


def test_launch_makes_the_results_folder_and_only_needs_an_identical_sibling():
    """Jobs that start together raced to create <env>/ over NFS; only= may submit nothing but the missing half of a pair."""
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(f"{d}/scripts/farmshare"), os.makedirs(f"{d}/.venv/bin"), os.makedirs(f"{d}/logs/slurm")
        shutil.copy(os.path.join(ROOT, "scripts/farmshare/step4_gap.sh"), f"{d}/scripts/farmshare/")
        # stubs: an empty queue, a layout that passes, and a submit that records its job script and demands the parent folder
        stubs = {".venv/bin/python": "exit 0", "squeue": "exit 0",
                 "scripts/farmshare/submit.sh": 'shift; a=("$@"); '
                 'while [[ $1 != --results-dir ]]; do [[ $1 == --env ]] && e=$2; [[ $1 == --run-id ]] && r=$2; shift; done; '
                 '[[ -d $2 ]] || exit 7; printf "%q " "${a[@]}" > logs/slurm/step4_${e}_$r.sh'}
        for name, body in stubs.items():
            with open(f"{d}/{name}", "w") as f:
                f.write(f"#!/bin/bash\n{body}\n")
            os.chmod(f"{d}/{name}", 0o755)

        def run(*args):
            return subprocess.run(["bash", f"{d}/scripts/farmshare/step4_gap.sh", "run", "tomato", *args],
                                  env=dict(os.environ, PATH=f"{d}:{os.environ['PATH']}", USER="x"), capture_output=True, text=True)

        assert run("submit").returncode == 0
        sibling = f"{d}/logs/slurm/step4_tomato_layout_goal_g37cam50_LN_noreg.sh"
        swap = f"{d}/logs/slurm/step4_tomato_layout_goal_g37cam50_LN_swap.sh"
        first = open(swap).read()
        os.remove(swap)
        assert run("only=swap", "submit").returncode == 0 and open(swap).read() == first
        os.remove(swap)
        assert run("only=swap", "ppo.ent_coef=0.5", "id=g37cam50", "submit").returncode != 0 and not os.path.exists(swap)
        os.remove(sibling)
        assert run("only=swap", "submit").returncode != 0 and not os.path.exists(swap)


if __name__ == "__main__":
    bad = 0
    only = sys.argv[1:]
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn) and (not only or name in only):
            try:
                fn()
                print(f"  [PASS] {name}")
            except Exception as e:  # noqa: BLE001
                bad += 1
                print(f"  [FAIL] {name}: {type(e).__name__}: {e}")
    sys.exit(bad)
