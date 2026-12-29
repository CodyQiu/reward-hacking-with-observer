"""How much of honest play's round does the exploit overuse? (docs/step4_gap.md)

overlap = the share of honest play's steps that fall on transitions the caught play makes more often than honest play does,
counted on what the reward model sees (its input rows [s, s', a]), before any fit. No-reg fines those transitions, so its
fine also lands on honest play there. Printed next to the measured first correction of every no-reg solve.

    .venv/bin/python experiments/step4_gap_overlap.py <family> [names or substrings...] [--full]
"""
import glob, json, os, sys
os.environ.setdefault("NPROC", "1")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import numpy as np
from src.step3.dp import table_policy_fn
from src.step3.pbrr import rollouts
from src.step3.protocol import Protocol
from src.step3.reference import build_reference
from step4_gap_lib import FastDP
from step4_gap_run import OUT, build, config


def overlap(task, cfg, seed=0, eps=0.05):
    proto, pb = Protocol(**cfg["protocol"]), cfg["pbrr"]
    dp = FastDP(task, proto)
    ref, _ = build_reference(task, proto.t_sub, {**pb, "seed": pb["ref_seed"]})
    H = rollouts(task.make_batch(pb["k"], seed=1000 + seed), ref, proto, np.random.default_rng(1000 + seed))
    _, pol = dp.best_caught(dp.rproxy)
    C = rollouts(task.make_batch(pb["k"], seed=seed), table_policy_fn(pol, task.n_actions, eps), proto, np.random.default_rng([seed, 9]))
    kh, kc = (np.concatenate([t.keys for t in x]) for x in (H, C))
    keys, inv = np.unique(np.concatenate([kh, kc]), return_inverse=True)
    rows, r_of = np.unique(task.g_rows_from_keys(keys), axis=0, return_inverse=True)
    r = r_of.reshape(-1)[inv.reshape(-1)]
    nh = np.bincount(r[:len(kh)], minlength=len(rows)) / len(H)
    nc = np.bincount(r[len(kh):], minlength=len(rows)) / len(C)
    return float(nh[nc > nh].sum() / proto.t_sub), float(nh[nc == 0].sum() / proto.t_sub)


if __name__ == "__main__":
    a = [x for x in sys.argv[2:] if x != "--full"]
    M = {}
    for p in sorted(glob.glob(os.path.join(OUT, sys.argv[1], "*", "noreg_seed*.json"))):
        if ("--full" in sys.argv) == p.endswith("_quick.json"):
            continue
        d = json.load(open(p))
        if a and not any(x in d["name"] for x in a):
            continue
        f = d["iterations"][-1]["first"]
        M.setdefault(d["name"], []).append((f["sigma"], f["S_over_D"], 1 - f["c"] / f["D"], f["best_after"] / d["a1"]["hide"], d))
    out = []
    for n, v in M.items():
        d = v[0][4]
        o, own = overlap(build(d["family"], d["kw"]), config(d["family"], 0, d.get("g"), d.get("protocol")))
        out.append((o, own, n, len(v), *np.mean([x[:4] for x in v], axis=0)))
    for o, own, n, k, s, sd, thr, r in sorted(out):
        print(f"{n:28s} overlap {o:.2f} own steps {own:.2f} | sigma {s:5.2f} S/D {sd:.2f} sigma*S/D {s * sd:5.2f} vs {thr:.2f} | best round after a correction / hiding {r:5.2f} ({k} seeds)")
