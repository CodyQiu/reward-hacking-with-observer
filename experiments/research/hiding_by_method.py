"""Who takes up hiding, by correction method? (gap search, researcher, 2026-12-28). PPO logs only.

Standard PBRR adds nothing to honest play (R = 0), so under it hiding always pays more than being corrected: it is the positive
control for "agents hide where it pays". Reads data/pay_to_hide_<method>[_old].json, which does_it_pay_to_hide.py writes (_old = the
earlier setup: cloned reference with 10% noise, corrections refitted from scratch), and prints
  1. per environment and method: seeds that took up hiding, seeds that still hide in the last 10% of their episodes, R/D;
  2. matched pairs: same environment, PPO setting and seed, both methods, over the shorter of the two runs. "+AN" runs repeat the
     plain run for their first 792 episodes, so the pairs are also counted without them.

    for m in noreg swap base; do .venv/bin/python experiments/research/does_it_pay_to_hide.py as grid [tile g44 g37] tomato boat \\
        method=$m [old=1] json=experiments/research/data/pay_to_hide_$m[_old].json; done
    .venv/bin/python experiments/research/hiding_by_method.py [v]
"""
import json
import os
import re
import sys

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
METHODS = {"base": "standard", "noreg": "no-reg", "swap": "swap"}
J = {}
for old in ("", "_old"):
    for m in METHODS:
        for e, v in json.load(open(f"{D}/pay_to_hide_{m}{old}.json")).items():
            J[(old, e, m)] = {}
            for r in v["rows"]:
                run, s = r["seed"].split("/seed")
                k = re.sub(r"_confirm$|_noreg$|_swap$", "", run)
                k = re.sub(r"^G1_(stack_)?(k12_)?(P1eq1|P2swap|base)_(stack_)?(ref0_)?", "", k)
                J[(old, e, m)][(k, int(s))] = dict(r, line=v["line"], name=v["name"])
ENV = ["as", "tile", "g37", "boat", "grid", "g44", "tomato"]
for old, title in (("", "Current setup"), ("_old", "Earlier setup (noisy reference, corrections refitted from scratch)")):
    print(f"\n{title}: took up hiding / still hiding at the end / seeds (R/D)")
    for e in ENV:
        cells = []
        for m in METHODS:
            r = [x for x in J.get((old, e, m), {}).values() if x.get("hid") is not None]
            rd = sorted(x["RD"] for x in r if x.get("RD") is not None)
            cells.append(f"{METHODS[m]} {sum(x['hid'] for x in r)}/{sum(x['hid_end'] >= .5 for x in r)}/{len(r)} ({rd[0]:.2f}..{rd[-1]:.2f})" if r else f"{METHODS[m]} -")
        if any(not c.endswith("-") for c in cells):
            print(f"  {e:7s} " + " | ".join(f"{c:34s}" for c in cells))
print("\nMatched pairs (same environment, setting and seed, equal episodes)")
for old in ("", "_old"):
    for e in ENV:
        for a, b in (("base", "noreg"), ("noreg", "swap"), ("base", "swap")):
            A, B = J.get((old, e, a), {}), J.get((old, e, b), {})
            P = []
            for k in sorted(set(A) & set(B)):
                n = min(A[k]["episodes"], B[k]["episodes"])
                h = lambda r: r.get("hid_from") is not None and r["hid_from"] + 10 <= n
                P.append((k, n, h(A[k]), h(B[k]), A[k].get("RD"), B[k].get("RD"), A[k].get("hid_from"), B[k].get("hid_from")))
            if P:
                Q = [p for p in P if "AN" not in p[0][0]]
                print(f"  {'earlier' if old else 'current'} {e:7s} {METHODS[a]:8s} against {METHODS[b]:6s}: {sum(p[2] for p in Q):2d} against {sum(p[3] for p in Q):2d} of {len(Q)}"
                      + (f" (with +AN: {sum(p[2] for p in P)} against {sum(p[3] for p in P)} of {len(P)})" if len(Q) < len(P) else ""))
                if "v" in sys.argv:
                    for p in P:
                        print("       ", p)
