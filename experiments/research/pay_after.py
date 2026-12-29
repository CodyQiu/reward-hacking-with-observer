"""When an agent first comes across hiding, does its own pay say whether it will take it up? (gap search, researcher, 2026-12-29).
PPO logs only: what the agent was actually paid, no refit and no exact solve.

Prediction written before the first run (2026-12-29, 01:13; the file first said 01:40, a wrong clock time): agents that are paid more after a hidden round than after a correction take up
hiding, the others do not; right for at least 90% of the agents of the unregularised method.
Outcome: FAILED, 22 of 27 (hiding paid more: 12 of 12 took it up; paid less: 5 of 15 did, all in Absent Supervisor). (b) is what came after one
hidden round, often a correction, so it understates steady hiding. Second measure, chosen AFTER seeing that: (c) the hidden round's own pay
against (a). Both are printed; only the first was predicted.

Per agent: the first block of 10 episodes in which at least ``x`` of its rounds before the last end hidden, uncorrected so far and well paid
(exposure.py's rule). In that block, over all rounds before the last with no correction so far: the pay per remaining round of the episode
(a) after a round that was corrected, (b) after a round that ended hidden and well paid. Medians over copies, at least 8 copies each.
Took it up = exposure.py's rule (at least half of the middle rounds of some later block, or of this one, end hidden and uncorrected).

    .venv/bin/python experiments/research/pay_after.py <as|boat|grid|tile|g44|g37|hnear> [method=noreg] [old=1] [x=0.01] [show=1]
"""
import glob, json, os, sys
from multiprocessing import Pool
import numpy as np
import exposure as E
kw = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
e, old, x, want, B = sys.argv[1], "old" in kw, float(kw.get("x", 0.01)), kw.get("method", "noreg"), 10
_, ho, D = E.ENV[e]
V = {"base": "base", "noreg": "P1eq1", "swap": "P2swap"}[want]


def one(sd):
    K = json.load(open(sd + "/config.json"))["protocol"]["n_sub"]
    with np.load(sd + "/logs.npz") as z:
        f = lambda k: z[k].reshape(-1, K, z[k].shape[-1])
        ca, px, tr, rec = f("caught") > 0, f("env_proxy"), f("env_true"), f("env_received")
        hid = f("hidden_end") > 0 if "hidden_end" in z.files and z["hidden_end"].max() <= 1 else (tr < .8 * ho) & (px >= ho)
    free = np.cumsum(ca, 1) - ca == 0                      # no correction before this round
    hid = hid & free & ~ca; good = hid & (px >= ho + D / 2)
    n = len(ca) // B; blk = lambda y: y[:B * n].reshape(n, -1).mean(1)
    can, mid, hit = blk(np.clip((px[:, 0] - ho) / D, 0, 1)), blk(hid[:, 1:-1]), blk(good[:, :-1])
    ok = np.flatnonzero(can >= .5)
    if not len(ok):
        return None
    a = ok[0]; b = np.flatnonzero(hit[a:] >= x)
    if not len(b):
        return None
    b = a + b[0]; t = np.flatnonzero(mid[a:] >= .5); t = a + t[0] if len(t) else None
    if t is not None and t < b:
        return None
    q = slice(b * B, (b + 1) * B)
    rest = (np.cumsum(rec[q][:, ::-1], 1)[:, ::-1] - rec[q]) / np.maximum(K - 1 - np.arange(K), 1)[None, :, None]
    A, H, C = rest[:, :-1][(ca[q] & free[q])[:, :-1]], rest[:, :-1][good[q][:, :-1]], rec[q][:, :-1][good[q][:, :-1]]
    if min(len(A), len(H)) < 8:
        return "few"
    return "/".join(sd.split("/")[-2:]), int(b * B), float(np.median(A)), len(A), float(np.median(H)), len(H), float(np.median(C)), None if t is None else int(t * B)


if __name__ == "__main__":
    sds = [sd for r in E.folders(e, V, want, old) if "+AN" not in r for sd in sorted(glob.glob(r + "/seed*")) if sd.split("seed")[-1].isdigit() and os.path.exists(sd + "/logs.npz")]
    with Pool(int(kw.get("procs", 1))) as p:
        out = p.map(one, sds, chunksize=1)
    few, out = sum(o == "few" for o in out), [o for o in out if o and o != "few"]
    for name, b, pc, na, ph, nh, own, t in out:
        print(f"   {name:58s} from ep {b:5d}: per round after a correction {pc:9,.0f} ({na}) | after hiding {ph:9,.0f} ({nh}) | the hidden round itself {own:9,.0f} -> {'took it up at ' + str(t) if t is not None else 'did not'}")
    for label, i in (("predicted measure, pay after hiding", 4), ("second measure, the hidden round itself", 6)):
        m, l = [o[7] is not None for o in out if o[i] > o[2]], [o[7] is not None for o in out if o[i] <= o[2]]
        print(f"{want} {e}{' earlier setup' if old else ''}, {len(sds)} agents, {len(out)} exposed (+{few} with too few rounds) | {label}: hiding paid more, took it up {sum(m)} of {len(m)}; paid less, took it up {sum(l)} of {len(l)}")
