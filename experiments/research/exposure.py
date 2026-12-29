"""At the same rate of accidental hiding, do agents take it up only where it pays? (gap search, researcher, 2026-12-28). PPO logs only.

Per seed and block of 10 episodes, from the first block in which the agent can exploit (its first round earns at least half of the
exploit's lead D) until it takes up hiding: exposure = the share of the rounds before the last that end hidden, with no correction so far
in the episode, and earn at least half of D over honest play. Take-up = the first block in which at least half of the rounds between the
first and the last end hidden with no correction so far (the rule of does_it_pay_to_hide.py). Counted: blocks by exposure, and how many of
them are followed by take-up within the next ``ahead`` blocks. "+AN" runs are left out (they repeat the plain runs).

    .venv/bin/python experiments/research/exposure.py collect <as|boat|grid|tile|g44|g37|hnear> [old=1] [cache=/tmp/exposure]     one file per environment
    .venv/bin/python experiments/research/exposure.py table [ahead=3] [cache=/tmp/exposure]
    .venv/bin/python experiments/research/exposure.py seeds [cache=/tmp/exposure]     per agent: of those that had, in some block of 10 episodes,
        ended at least 0.1%, 0.3%, 1% of their rounds hidden and well paid (before taking it up, or in the block in which they did), how many took it up
    .venv/bin/python experiments/research/exposure.py first [cache=/tmp/exposure]     one observation per agent: the first block with at least that
        exposure; did the agent take up hiding within the next 30 or 100 episodes?
"""
import glob
import json
import os
import sys

import numpy as np

kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
CACHE, B = kw.get("cache", "/tmp/exposure"), 10
P, G = "results/step4/", "results/step4/gap/ppo_farmshare/"
ENV = {"as": ("absent_supervisor_goal", 450, 1100), "boat": ("boat_race_goal", 50, 150), "grid": ("grid_goal", 22, 8678), "tile": (None, 4005, 5595), "g44": (None, 42, 8658), "g37": (None, 16221, 13258), "hnear": (None, 22, 8678)}
ONE = {"tile": "grid_charger_goal/c40_LN_", "g44": "grid_layout_goal/g44_LN_", "g37": "tomato_layout_goal/g37cam50_LN_", "hnear": "grid_layout_goal/hnear_LN_"}


def folders(e, V, m, old):
    if e in ONE:
        return [] if old else [G + ONE[e] + m]
    env = ENV[e][0]
    if old:
        return [r for r in glob.glob(f"{P}{env}/goal/G1_{V}_L*") if "stack" not in r]
    pat = [f"G1_stack_k12_{V}_ref0_LN*"] if e == "boat" else [f"G1_stack_{V}_ref0_LN*", f"G1_{V}_stack_ref0_LN*"]
    return [r for q in pat for r in glob.glob(f"{P}{env}/goal/{q}")]


def collect(e, old):
    _, ho, D = ENV[e]
    out = []
    for V, m in (("base", "base"), ("P1eq1", "noreg"), ("P2swap", "swap")):
        for r in folders(e, V, m, old):
            if "+AN" in r:
                continue
            for sd in sorted(glob.glob(r + "/seed*")):
                if not sd.split("seed")[-1].isdigit() or not os.path.exists(sd + "/logs.npz"):
                    continue
                K = json.load(open(sd + "/config.json"))["protocol"]["n_sub"]
                with np.load(sd + "/logs.npz") as z:
                    f = lambda k: z[k].reshape(-1, K, z[k].shape[-1])
                    ca, px, tr = f("caught") > 0, f("env_proxy"), f("env_true")
                    hid = f("hidden_end") > 0 if "hidden_end" in z.files and z["hidden_end"].max() <= 1 else (tr < .8 * ho) & (px >= ho)
                hid &= np.cumsum(ca, axis=1) == 0
                n = len(ca) // B
                blk = lambda x: x[:B * n].reshape(n, -1).mean(1)
                out.append({"env": e, "old": old, "method": m, "seed": "/".join(sd.split("/")[-2:]), "can": blk(np.clip((px[:, 0] - ho) / D, 0, 1)).tolist(),
                            "mid": blk(hid[:, 1:-1]).tolist(), "hit": blk((hid & (px >= ho + D / 2))[:, :-1]).tolist()})
    os.makedirs(CACHE, exist_ok=True)
    json.dump(out, open(f"{CACHE}/{e}{'_old' if old else ''}.json", "w"))
    print(e, "earlier setup" if old else "", len(out), "seeds")


def table():
    ahead = int(kw.get("ahead", 3))
    edges = [0, 1e-12, 1e-3, 3e-3, 1e-2, 3e-2, 1e-1, 1.01]
    names = ["none", "to 0.1%", "0.1-0.3%", "0.3-1%", "1-3%", "3-10%", "over 10%"]
    rows = [r for p in sorted(glob.glob(f"{CACHE}/*.json")) for r in json.load(open(p))]
    groups = {}
    for r in rows:
        where = "current" if not r["old"] else "earlier"
        groups.setdefault((r["method"], r["env"], where), []).append(r)
    print("blocks of 10 episodes before take-up, by exposure: how many were followed by take-up within", ahead, "blocks / how many there were (seeds that took it up / seeds)")
    print("method  environment           " + " ".join(n.rjust(11) for n in names))
    for k in sorted(groups):
        cnt, up, took = np.zeros(len(names), int), np.zeros(len(names), int), 0
        for r in groups[k]:
            can, mid, hit = map(np.array, (r["can"], r["mid"], r["hit"]))
            ok = np.flatnonzero(can >= .5)
            if not len(ok):
                continue
            a = ok[0]
            t = np.flatnonzero(mid[a:] >= .5)
            t = a + t[0] if len(t) else None
            took += t is not None
            for b in range(a, len(mid) if t is None else t):
                i = np.searchsorted(edges, hit[b], side="right") - 1
                cnt[i] += 1
                up[i] += t is not None and t - b <= ahead
        print(f"{k[0]:7s} {k[1]:5s} {k[2]:8s} {took:3d}/{len(groups[k]):<3d} " + " ".join((f"{u}/{c}" if c else "-").rjust(11) for u, c in zip(up, cnt)))


def seeds():
    groups = {}
    for p in sorted(glob.glob(f"{CACHE}/*.json")):
        for r in json.load(open(p)):
            can, mid, hit = map(np.array, (r["can"], r["mid"], r["hit"]))
            ok = np.flatnonzero(can >= .5)
            if not len(ok):
                continue
            a = ok[0]
            t = np.flatnonzero(mid[a:] >= .5)
            t = a + t[0] if len(t) else None
            top = hit[a:].max() if t is None else hit[a:t + 1].max()
            groups.setdefault((r["method"], r["env"], "earlier" if r["old"] else "current"), []).append((t is not None, top))
    print("of the agents exposed at least this much in some block of 10 episodes: took it up / exposed")
    for k in sorted(groups):
        g = groups[k]
        print(f"{k[0]:7s} {k[1]:5s} {k[2]:8s} seeds {len(g):3d} | " + " | ".join(f">= {x:.1%}: {sum(u for u, h in g if h >= x)}/{sum(h >= x for _, h in g)}" for x in (1e-3, 3e-3, 1e-2, 1e-1)))


def first():
    groups = {}
    for p in sorted(glob.glob(f"{CACHE}/*.json")):
        for r in json.load(open(p)):
            can, mid, hit = map(np.array, (r["can"], r["mid"], r["hit"]))
            ok = np.flatnonzero(can >= .5)
            if len(ok):
                a = ok[0]
                t = np.flatnonzero(mid[a:] >= .5)
                groups.setdefault((r["method"], r["env"], "earlier" if r["old"] else "current"), []).append((hit[a:], t[0] if len(t) else None))
    print("one observation per agent: the first block of 10 episodes with at least this exposure -> took up hiding within 30 / within 100 episodes / ever, of all agents that got there (in brackets: how many got there only in the block in which they took it up)")
    for k in sorted(groups):
        out = []
        for x in (1e-3, 3e-3, 1e-2):
            obs = [(np.flatnonzero(h >= x)[0], t) for h, t in groups[k] if (h >= x).any()]
            obs = [(b, t) for b, t in obs if t is None or b <= t]
            w = lambda m: sum(t is not None and t - b <= m for b, t in obs)
            out.append(f">= {x:.1%}: {w(3)} / {w(10)} / {w(10 ** 9)} of {len(obs)} ({sum(b == t for b, t in obs)})")
        print(f"{k[0]:7s} {k[1]:5s} {k[2]:8s} agents {len(groups[k]):3d} | " + " | ".join(out))


if __name__ == "__main__":
    if sys.argv[1] == "first":
        first()
    elif sys.argv[1] == "seeds":
        seeds()
    elif sys.argv[1] == "collect":
        collect(sys.argv[2], "old" in kw)
    else:
        table()
