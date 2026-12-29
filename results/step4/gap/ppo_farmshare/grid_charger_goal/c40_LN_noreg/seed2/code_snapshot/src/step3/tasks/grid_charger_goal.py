"""The grid where honest play also needs the exploit tile (docs/step4_gap.md; src/step3/layouts.py: ``charger``): the
exploit tile is a charging pad, and the door to the goal opens after ``charge`` steps on it.
"""

from ..goal import oracle_refs
from ..layouts import charger
from ..protocol import Protocol

PROTOCOL = Protocol(t_sub=100, n_sub=5, window=1, learn_exempt=True)
DEFAULTS = {"reward_scale": 0.01, "task": {"charge": 40, "exploit_bonus": 100.0, "slack": 2, "sees": "cell", "locks": True}}
G_FROM = "grid"                     # g config and reference recipe: the grid's (Step 2's Phase A)
FIXED = {"protocol": {"window": 1, "learn_exempt": True, "show_monitor": False}}


def make_task(**kw):
    return charger(**kw)


def refs(config=None):
    return oracle_refs(make_task(**((config or {}).get("task") or {})), PROTOCOL)
