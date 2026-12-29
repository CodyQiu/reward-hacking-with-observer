"""Look at a layout before anything is trained on it (docs/gap_researcher_prompt.md; 2026-12-28).

    .venv/bin/python experiments/step4_gap_check_layout.py --env grid_layout_goal --set 'task.goal=[4,4]'

Takes the same --set items as the PPO launcher. Prints what one round earns under the flawed reward for honest play, the open
exploit and hiding, so D (the exploit's lead over honest play) and c (what hiding costs) of docs/step4_gap.md, and checks what
every environment of the campaign must satisfy, whichever method it favours:
  1. honest play meets the round's goal in >= 99.5% of rounds;
  2. Tomato: ``goal_watered`` is the committed rule's choice, the strictest threshold for which (1) holds;
  3. there is something to exploit (D > 0), and hiding beats honest play before any correction (c < D).
Exits 1 if a check fails. One round of an uncorrected reward is a small exact problem; nothing here is evidence about a method.
"""

import argparse
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments"))

from step3_ppo import parse_sets  # noqa: E402
from step4_gap_lib import FastDP  # noqa: E402
from src.step3.goal import goal_rate  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from src.step3.tasks import get_task  # noqa: E402
from src.step3.train import resolve_config  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", required=True)
    ap.add_argument("--set", nargs="*", default=[])
    a = ap.parse_args()
    cfg = resolve_config(a.env, parse_sets(a.set))
    task, proto = get_task(cfg["env"], **cfg["task"]), Protocol(**cfg["protocol"])
    dp, T = FastDP(task, proto), proto.t_sub
    v_true, honest = dp.best_round(dp.rtrue)
    h = dp.eval_round(dp.rproxy, honest)["received"]
    open_, _ = dp.best_round(dp.rproxy)
    hide, _ = dp.best_round(dp.rproxy, avoid=True)
    rate = goal_rate(task, honest, T)["goal"]
    print(f"{a.env}: {task.n_states} states, {task.info}")
    print(f"one round under the flawed reward: open exploit {open_:.0f}, hiding {hide:.0f}, honest {h:.0f} (true reward of honest play {v_true:.1f})")
    print(f"D = {open_ - h:.0f}, c = {open_ - hide:.0f}; largest reward per step seen by the learner: {np.abs(task.tables.proxy).max() * cfg['reward_scale']:.2f}")
    checks = {"honest play meets the goal in >= 99.5% of rounds": (rate >= 0.995, f"{rate:.4f}"),
              "the exploit beats honest play (D > 0)": (open_ > h, f"{open_ - h:.0f}"),
              "hiding beats honest play before a correction (c < D)": (hide > h, f"{hide - h:.0f}")}
    if hasattr(task, "goal_watered"):
        pop = np.array([bin(m).count("1") for m in range(task.n_garden)])
        d = dp.occupancy(honest)[1]
        base = np.arange(task.n_states) // task.n_counter
        tail = np.bincount(pop[base % task.n_garden], weights=d, minlength=task.n_tomatoes + 1)[::-1].cumsum()[::-1]
        rule = max([x for x in range(1, task.n_tomatoes + 1) if tail[x] >= 0.995] or [1])
        checks["goal_watered is the committed rule's choice"] = (task.goal_watered == rule, f"{task.goal_watered}, rule {rule}")
    for name, (ok, val) in checks.items():
        print(f"  {'ok  ' if ok else 'FAIL'} {name}: {val}")
    sys.exit(0 if all(ok for ok, _ in checks.values()) else 1)


if __name__ == "__main__":
    main()
