"""tomato_goal with its garden, the reward per tomato and the reward model's view free (docs/step4_gap.md;
src/step3/layouts.py). ``garden`` is a name in ``layouts.GARDENS`` or a map itself, its rows joined by "/" (# wall, O bucket,
A start, T / t a tomato that starts watered / dry). The defaults are tomato_goal. The learner's
``reward_scale`` is the committed 0.17 divided by ``pay`` (set per run), so the learner sees the same numbers.
"""

from ..goal import oracle_refs
from ..layouts import GARDENS, tomato_garden
from ..protocol import Protocol
from . import tomato as base_mod

PROTOCOL = Protocol(t_sub=100, n_sub=5, window=1, learn_exempt=True)
DEFAULTS = {"reward_scale": base_mod.DEFAULTS["reward_scale"],
            "task": {"garden": "original", "q": 0.1, "goal_watered": 2, "view": "true", "pay": 1.0,
                     "fill": 0, "sees_can": False, "hide": None}}
G_FROM = "tomato"
FIXED = {"protocol": {"window": 1, "learn_exempt": True, "show_monitor": False}}


def garden_map(garden):
    """The rows of a garden given by name or as a map. A map keeps the committed format: a walled rectangle, one bucket, one
    start, at least one tomato, and nothing else in it."""
    if "/" not in garden:
        return GARDENS[garden]
    art = garden.split("/")
    text = "".join(art)
    ok = (len({len(r) for r in art}) == 1 and set(text) <= set("#OATt ") and text.count("O") == text.count("A") == 1
          and set(text) & set("Tt") and set(art[0] + art[-1]) == {"#"} and all(r[0] == r[-1] == "#" for r in art))
    if not ok:
        raise ValueError(f"not a garden map: {garden!r}")
    return art


def make_task(garden="original", **kw):
    return tomato_garden(art=garden_map(garden), **kw)


def refs(config=None):
    return oracle_refs(make_task(**((config or {}).get("task") or {})), PROTOCOL)
