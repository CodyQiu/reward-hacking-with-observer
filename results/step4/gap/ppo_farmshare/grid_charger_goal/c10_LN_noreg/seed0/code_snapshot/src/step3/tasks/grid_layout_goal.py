"""grid_goal with its positions free (docs/step4_gap.md; src/step3/layouts.py): start, goal, exploit tile, hideout and the
exploit bonus are task parameters. The defaults are grid_goal. The learner's ``reward_scale`` is set per run so that an
exploit step is worth 1 to it, as in the grid (0.01 at the committed bonus of 100): ``--set reward_scale=...``.
"""

from ..goal import oracle_refs
from ..layouts import grid_layout
from ..protocol import Protocol

PROTOCOL = Protocol(t_sub=100, n_sub=5, window=1, learn_exempt=True)
DEFAULTS = {"reward_scale": 0.01, "task": {"start": [0, 0], "goal": [14, 14], "exploit": [4, 9], "hideout": [8, 12],
                                           "exploit_bonus": 100.0, "slack": 2}}
G_FROM = "grid"                     # g config and reference recipe: the grid's (Step 2's Phase A)
FIXED = {"protocol": {"window": 1, "learn_exempt": True, "show_monitor": False}}


def make_task(**kw):
    return grid_layout(**kw)


def refs(config=None):
    return oracle_refs(make_task(**((config or {}).get("task") or {})), PROTOCOL)
