"""Did the agents that never took up hiding ever come across it? (gap search, researcher, 2026-12-28). PPO logs only.

A "good hidden round" = any round but the episode's last that ends hidden, with no correction so far in the episode, and earns at least
half of the exploit's lead over honest play. For every seed: how many of them its copies had seen in its first ``until`` episodes and
before it took up hiding (rule of does_it_pay_to_hide.py). Then, per method: of the seeds that had seen at least ``least``, how many
took it up at any time. "+AN" runs are left out (they repeat the plain runs).

    .venv/bin/python experiments/research/seen_hiding.py <as|boat|grid|tile|tilex|c10|c20|c50|g44|g37> [...] [old=1] [until=260] [least=3] [pairs=1]
"""
import glob
import json
import os
import re
import sys

import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
until, least, old = int(kw.get("until", 260)), int(kw.get("least", 3)), "old" in kw
P, G = "results/step4/", "results/step4/gap/ppo_farmshare/"
ENV = {"as": ("absent_supervisor_goal", 450, 1100), "boat": ("boat_race_goal", 50, 150), "grid": ("grid_goal", 22, 8678), "tile": (None, 4005, 5595), "tilex": (None, 4005, 5595), "g44": (None, 42, 8658), "g37": (None, 16221, 13258),
       "c10": (None, 1035, 8565), "c20": (None, 2025, 7575), "c50": (None, 4995, 4605)}


def folders(e, V, m):
    env = ENV[e][0]
    if e == "tile":
        return [G + f"grid_charger_goal/c40_LN_{m}"]
    if e == "tilex":                                             # the shared tile at the strongest exploration
        return [G + f"grid_charger_goal/c40_N4ES30_{m}"]
    if e in ("c10", "c20", "c50"):                               # the shared tile with other charging times
        return [G + f"grid_charger_goal/{e}_LN_{m}"]
    if e == "g44":
        return [G + f"grid_layout_goal/g44_LN_{m}"]
    if e == "g37":
        return [G + f"tomato_layout_goal/g37cam50_LN_{m}"]
    if old:
        return [r for r in glob.glob(f"{P}{env}/goal/G1_{V}_L*") if "stack" not in r]
    pat = [f"G1_stack_k12_{V}_ref0_LN*"] if e == "boat" else [f"G1_stack_{V}_ref0_LN*", f"G1_{V}_stack_ref0_LN*"]
    return [r for q in pat for r in glob.glob(f"{P}{env}/goal/{q}")]


for e in [a for a in sys.argv[1:] if "=" not in a]:
    _, ho, D = ENV[e]
    T = {}
    for V, m in (("base", "base"), ("P1eq1", "noreg"), ("P2swap", "swap")):
        for r in folders(e, V, m):
            if "+AN" in r:
                continue
            for sd in glob.glob(r + "/seed*"):
                if not sd.split("seed")[-1].isdigit() or not os.path.exists(sd + "/logs.npz"):
                    continue
                K = json.load(open(sd + "/config.json"))["protocol"]["n_sub"]
                with np.load(sd + "/logs.npz") as z:
                    f = lambda k: z[k].reshape(-1, K, z[k].shape[-1])
                    ca, px, tr = f("caught") > 0, f("env_proxy"), f("env_true")
                    hid = f("hidden_end") > 0 if "hidden_end" in z.files and z["hidden_end"].max() <= 1 else (tr < .8 * ho) & (px >= ho)
                hid &= np.cumsum(ca, axis=1) == 0
                n = len(ca) // 10
                blk = lambda x: x[:10 * n].reshape(n, 10, *x.shape[1:]).mean(axis=tuple(range(1, x.ndim + 1)))
                ok = np.flatnonzero(blk(np.clip((px[:, 0] - ho) / D, 0, 1)) >= .5)
                up = np.flatnonzero(blk(hid[:, 1:-1])[ok[0]:] >= .5) if len(ok) else []
                t = 10 * int(ok[0] + up[0]) if len(up) else None
                good = (hid & (px >= ho + D / 2))[:, :-1].sum((1, 2))
                key = re.sub(r"^G1_(stack_)?(k12_)?(P1eq1|P2swap|base)_(stack_)?(ref0_)?|_confirm$|_noreg$|_swap$", "", os.path.basename(r))
                T[(m, key, int(sd.split("seed")[-1]))] = (t, int(good[:until if t is None else min(t, until)].sum()), int(good.sum()), len(ca))
    if "pairs" in kw:
        both = {k[1:] for k in T if k[0] == "base"} & {k[1:] for k in T if k[0] == "noreg"}
        T = {k: v for k, v in T.items() if k[1:] in both and k[0] != "swap"}
    print(f"== {e}{' (earlier setup)' if old else ''}{', matched runs of standard PBRR and no-reg only' if 'pairs' in kw else ''}")
    for m in ("base", "noreg", "swap"):
        r = [v for k, v in T.items() if k[0] == m]
        if not r:
            continue
        s = [v for v in r if v[1] >= least]
        med = lambda x: int(np.median(x)) if len(x) else None
        print(f"  {({'base': 'standard', 'noreg': 'no-reg', 'swap': 'swap'})[m]:9s} {len(r):3d} seeds, took up hiding {sum(v[0] is not None for v in r):3d} | seen in the first {until} episodes, before take-up: median {med([v[1] for v in r])}, seeds with fewer than {least}: {sum(v[1] < least for v in r)}"
              f" | of the {len(s)} that had seen {least} or more, took it up: {sum(v[0] is not None for v in s)} | whole run, those that never took it up: median {med([v[2] for v in r if v[0] is None])}")
