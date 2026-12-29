# one-correction screens: honest play, the best round and its outcome, against a hiding round.   step4_gap_anatomy.py <family> <substring>...
import json,glob,sys,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import numpy as np
fam=sys.argv[1]; subs=sys.argv[2:]
N=sorted({p.split("/")[-2] for p in glob.glob(f"{ROOT}/results/step4/gap/{fam}/*/*_quick.json")})
print(f"{'layout':34s} | no-reg: S/D sigma | honest/hiding by seed | best/hiding by seed, share that meets the goal | swap: S/D | honest/hiding | best/hiding, goal")
for n in N:
    if not any(s in n for s in subs): continue
    o=[]
    for m in ("noreg","swap"):
        r=[json.load(open(f)) for f in sorted(glob.glob(f"{ROOT}/results/step4/gap/{fam}/{n}/{m}_seed*_quick.json"))]
        if not r: o.append("-"); continue
        q=[x["iterations"][0]["first"] for x in r]; h=[x["a1"]["hide"] for x in r]
        o.append((np.mean([x["S_over_D"] for x in q]),np.mean([x["sigma"] for x in q]),[round(x["honest_after"]/y,2) for x,y in zip(q,h)],[round(x["best_after"]/y,2) for x,y in zip(q,h)],np.mean([x["best_after_goal"] for x in q])))
    a,b=o
    print(f"{n:34s} | "+(f"{a[0]:.2f} {a[1]:5.2f} | {a[2]} | {a[3]} {a[4]:.2f}" if a!="-" else "-")+" | "+(f"{b[0]:.2f} | {b[2]} | {b[3]} {b[4]:.2f}" if b!="-" else "-"))
