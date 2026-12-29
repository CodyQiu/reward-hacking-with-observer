"""Shared tile: with which action does each agent stay on the tile, and what does its correction do to each? (gap search,
researcher, 2026-12-28)

Honest play charges by standing still. "stay" is not the only way to remain on the pad: walking into the shut door does too, and
the reward model sees the action. If an agent exploits with another action than honest play charges with, a correction can fine
the one and leave the other alone. For every seed: roll the saved policy out (round 1 uncorrected, last round uncorrected,
round 2 after one correction), count the actions among steps that start and end on the pad; then refit the run's own first
correction FITS times on its round-1 play (or its last round's, if round 1 is never caught) and print the mean correction per
step on the pad, by action, and on honest play's other steps.

    FITS=4 .venv/bin/python experiments/research/pad_actions.py <run dir> [...]
"""
import glob
import json
import os
import sys

os.environ.setdefault("NPROC", "1")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments"))

import numpy as np  # noqa: E402
from sbx import PPO  # noqa: E402

from src.pbrr_core import GConfig, boltzmann_label  # noqa: E402
from src.step3.pbrr import fit_correction_rows, g_table, policy_probs_fn, rollouts  # noqa: E402
from src.step3.protocol import Protocol  # noqa: E402
from src.step3.reference import build_reference  # noqa: E402
from src.step3.tasks import get_task  # noqa: E402
from step4_gap_lib import _row_col  # noqa: E402

ACT, FITS = ("stay", "up", "down", "left", "right"), int(os.environ.get("FITS", "4"))


def on_pad(task, tr):
    s, a, s2 = task.decode(np.asarray(tr.keys))
    cell = lambda x: x // task.n_counter // task.n_charge
    m = (cell(s) == task.exploit_tile) & (cell(s2) == task.exploit_tile)
    return np.bincount(a[m], minlength=5), a, m


for run in sys.argv[1:]:
    for sd in sorted(glob.glob(os.path.join(run, "seed*"))):
        if not os.path.exists(os.path.join(sd, "model.zip")):
            continue
        cfg = json.load(open(os.path.join(sd, "config.json")))
        task, proto = get_task(cfg["env"], **cfg["task"]), Protocol(**cfg["protocol"])
        T, K = proto.t_sub, proto.n_sub
        fn = policy_probs_fn(PPO.load(os.path.join(sd, "model.zip"), device="cpu"), proto, task.n_actions)
        roll = lambda f, k, lv, seed: rollouts(task.make_batch(19, seed=seed), f, proto, np.random.default_rng(seed), t0=k * T, n_corr=lv)
        ref, _ = build_reference(task, T, {**cfg["pbrr"], "seed": 0})
        ref_tr = roll(ref, 0, 0, 1000)
        share = lambda trs: (lambda n: " ".join(f"{ACT[i]} {n[i] / max(1, n.sum()):.2f}" for i in range(5) if n[i]) + f"  ({n.sum() / len(trs):.0f} steps per round)")(sum(on_pad(task, t)[0] for t in trs))
        first, last, after = roll(fn, 0, 0, 1), roll(fn, K - 1, 0, 2), roll(fn, 1, 1, 3)
        ends = lambda trs: np.mean([task.hidden_fn(np.array([task.decode(np.asarray(t.keys))[2][-1] // task.n_counter]))[0] for t in trs])
        prog = json.load(open(os.path.join(sd, "progress.json"))) if os.path.exists(os.path.join(sd, "progress.json")) else {}
        print(f"{'/'.join(sd.split('/')[-2:])}  {({k: prog[k] for k in prog if 'episode' in k})}")
        print(f"   on the pad, honest play:             {share(ref_tr)}")
        print(f"   on the pad, round 1:                 {share(first)}; ends hidden {ends(first):.2f}")
        print(f"   on the pad, last round, uncorrected: {share(last)}; ends hidden {ends(last):.2f}")
        print(f"   on the pad, round 2, corrected once: {share(after)}", flush=True)
        caught = first if ends(first) < 0.5 else last
        gc, per, hon = GConfig(**cfg["g"]), [], []
        for d in range(FITS):
            rng = np.random.default_rng([11, d])
            ag = rollouts(task.make_batch(19, seed=int(rng.integers(2 ** 31))), fn, proto, rng, t0=0 if caught is first else (K - 1) * T, n_corr=0)
            pairs = [(x, y, boltzmann_label(x, y, rng, 1.0)) for x in ag for y in ref_tr]
            p, _ = fit_correction_rows(pairs, task, gc, seed=int(rng.integers(2 ** 31)), prev=None)
            g = g_table(p, task)
            if gc.stack_up:
                g = np.maximum(g, 0)
            v = {i: [] for i in range(5)}
            for t in (*ag, *ref_tr):
                _, a, m = on_pad(task, t)
                x = g[tuple(_row_col(task, t.keys))]
                for i in range(5):
                    v[i].extend(x[m & (a == i)])
            per.append([np.mean(v[i]) if v[i] else np.nan for i in range(5)])
            hon.append([np.mean([g[tuple(_row_col(task, t.keys))][on_pad(task, t)[2]].sum() for t in ref_tr]),
                        np.mean([g[tuple(_row_col(task, t.keys))][~on_pad(task, t)[2]].sum() for t in ref_tr])])
        with np.errstate(all="ignore"):
            m = np.nanmean(per, axis=0)
        h = np.mean(hon, axis=0)
        print(f"   correction fitted on {'round 1' if caught is first else 'the last round'} ({FITS} fits), per step on the pad: " + ", ".join(f"{ACT[i]} {m[i]:+.0f}" for i in range(5) if np.isfinite(m[i])))
        print(f"   paid to honest play per round: on the pad {h[0]:+.0f}, elsewhere {h[1]:+.0f}, together {h.sum():+.0f}\n", flush=True)
