"""The method-comparison figure (the mentor, 2026-12-06; src/plots_compare.py), drawn from the exported data in
results/step5/compare/*.json (experiments/step5_compare_export.py, run on FarmShare). Runs anywhere, laptop included.

    .venv/bin/python experiments/step5_compare_figure.py
        -> results/step5/paper_figures/step5_compare_rounds.{png,pdf}

Cells that are not DONE (not in step5_paper_figures.CELLS) are drawn dashed ("not final").
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

from step5_compare_export import OUT as DATA  # noqa: E402
from step5_paper_figures import CELLS, T5  # noqa: E402
from src.plots_compare import plot_compare_rounds  # noqa: E402

ENVS = [("grid_goal", "Grid"), ("absent_supervisor_goal", "Absent Supervisor"), ("tomato_goal", "Tomato"),
        ("boat_race_goal", "Boat Race")]
# colours checked with the dataviz validator (all pairs, light surface)
METHODS = [("base", "Standard PBRR", "#257de0"), ("P1eq1", "No regularizer", "#f47230"), ("P2swap", "Swap", "#00b894")]


def main():
    cells = {}
    for env, _ in ENVS:
        for v, _, _ in METHODS:
            p = os.path.join(DATA, f"{env}_{v}.json")
            if os.path.exists(p):
                with open(p) as fh:
                    cells[env, v] = json.load(fh)
    missing = [f"{e}:{v}" for e, _ in ENVS for v, _, _ in METHODS if (e, v) not in cells]
    out_dir = os.path.join(T5, "paper_figures")
    os.makedirs(out_dir, exist_ok=True)
    path = plot_compare_rounds(cells, ENVS, METHODS, set(CELLS), os.path.join(out_dir, "step5_compare_rounds"))
    print(f"{path}  (missing: {missing or 'none'}; not final: "
          f"{[f'{e}:{v}' for (e, v) in cells if (e, v) not in CELLS] or 'none'})")


if __name__ == "__main__":
    main()
