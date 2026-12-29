"""No-reg against the swap in the gap environments (docs/step4_gap.md), PPO, in the mentor's comparison format
(src/plots_compare.py: per round at the end of training, one line per seed; true return, goal, hidden, corrected).

    .venv/bin/python experiments/step4_gap_figure.py export <label> <run dir>     one run -> results/step4/gap/ppo/<label>_<method>.json
    .venv/bin/python experiments/step4_gap_figure.py draw                         -> results/step4/gap/figures/step4_gap_rounds.{png,pdf}

The export is small and holds everything the figure needs (per seed, per 24 episodes and per round: env means), so the
figure can be redrawn without the runs' logs.npz. A run is drawn dashed ("not final") until every one of its seeds has
finished and passed the best-response check (experiments/step4_br.py, gap <= 0.03).
"""

import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

from step4_gap_lib import FastDP, write_json  # noqa: E402
from step5_compare_export import BIN, export_seed  # noqa: E402
from step5_compare_export import OUT as COMMITTED  # noqa: E402
from step5_paper_figures import finished_seeds, latest_br  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from src.step3.tasks import get_task  # noqa: E402
from src.step3.train import ROOT  # noqa: E402

GAP = os.path.join(ROOT, "results", "step4", "gap")
PPO = os.path.join(GAP, "ppo")
# column label -> title; Absent Supervisor is the committed layout's FarmShare runs (results/step5/compare)
COLUMNS = [("absent_supervisor_goal", "Absent Supervisor\n(as committed)"), ("grid_near", "Grid:\nnear goal"),
           ("grid_charger", "Grid:\ncharging pad"), ("tomato_can", "Tomato:\nwatering can")]
METHODS = [("P1eq1", "No regularizer", "#f47230"), ("P2swap", "Swap", "#00b894")]


def method_of(cfg):
    g = cfg["g"]
    assert g.get("stack"), "corrections stack in every goal run"
    if g.get("l_minus_on") == "dispreferred":
        assert g.get("stack_up"), "the swap is floored"
        return "P2swap"
    return "P1eq1" if g.get("use_regularization") is False else "base"


def anchors(cfg):
    """True return of the proxy-optimal and of the best honest round, exactly, on the run's own task."""
    dp = FastDP(get_task(cfg["env"], **cfg["task"]), Protocol(**cfg["protocol"]))
    _, pol = dp.best_round(dp.rproxy)
    return {"hack": dp.eval_round(dp.rproxy, pol)["true"], "honest": dp.best_round(dp.rtrue)[0]}


def export(label, run_dir):
    seeds = finished_seeds(run_dir, partial=True)
    with open(os.path.join(seeds[0], "config.json")) as fh:
        cfg = json.load(fh)
    K, m = int(cfg["protocol"]["n_sub"]), method_of(cfg)
    checks = {}
    for s in seeds:
        br = latest_br(run_dir, s)
        checks[os.path.basename(s)] = None if br is None else {"gap": br["gap"], "gap_se": br["gap_se"], "episodes": br["episodes"],
                                                              "policy": br["policy"]["end_state"], "best_response": br["best_response"]["end_state"]}
    out = {"label": label, "env": cfg["env"], "variant": m, "run": os.path.basename(os.path.normpath(run_dir)), "K": K, "bin": BIN,
           "n_envs": int(cfg["n_envs"]), "task": cfg["task"], "ppo": cfg["ppo"], "reward_scale": cfg["reward_scale"], "g": cfg["g"],
           "pbrr": cfg["pbrr"], "finished": {os.path.basename(s): os.path.exists(os.path.join(s, "metrics.json")) for s in seeds},
           "best_response_check": checks, "anchors": anchors(cfg), "seeds": {os.path.basename(s): export_seed(s, K) for s in seeds}}
    p = os.path.join(PPO, f"{label}_{m}.json")
    write_json(p, out)
    print(p, "seeds", list(out["seeds"]), "episodes", [d["episodes"] for d in out["seeds"].values()], "finished", out["finished"], "checks", checks)


def draw():
    from src.plots_compare import plot_compare_rounds
    cells, final = {}, set()
    for lab, _ in COLUMNS:
        for v, _, _ in METHODS:
            p = os.path.join(COMMITTED if lab == "absent_supervisor_goal" else PPO, f"{lab}_{v}.json")
            if not os.path.exists(p):
                continue
            with open(p) as fh:
                d = json.load(fh)
            cells[lab, v] = d
            ch = d.get("best_response_check")
            if lab == "absent_supervisor_goal" or (all(d["finished"].values()) and ch and all(c and c["gap"] <= 0.03 for c in ch.values())):
                final.add((lab, v))
    cols = [(lab, t) for lab, t in COLUMNS if any((lab, v) in cells for v, _, _ in METHODS)]
    os.makedirs(os.path.join(GAP, "figures"), exist_ok=True)
    path = plot_compare_rounds(cells, cols, METHODS, final, os.path.join(GAP, "figures", "step4_gap_rounds"))
    print(path, "| missing:", [(lab, v) for lab, _ in COLUMNS for v, _, _ in METHODS if (lab, v) not in cells] or "none",
          "| not final:", [k for k in cells if k not in final] or "none")


if __name__ == "__main__":
    if sys.argv[1] == "export":
        export(sys.argv[2], os.path.abspath(sys.argv[3]))
    elif sys.argv[1] == "draw":
        draw()
    else:
        raise SystemExit(__doc__)
