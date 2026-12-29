"""One-correction screens by layout over seeds: best round after a correction / hiding, per seed.   step4_gap_seeds.py <family> <substring>..."""
import sys
import numpy as np
from step4_gap_rank import rows
R = {}
for sub in sys.argv[2:]:
    R.update(rows(sys.argv[1], sub))
print(f"{'layout':28s} | no-reg: best round after a correction / hiding, by seed | sigma  S/D  product vs 1-c/D | swap: same, by seed | its best round: goal, true of honest")
for n, r in R.items():
    a, b = r["noreg"], r["swap"]
    g = lambda x, k: np.array([y[k] for y in x])
    print(f"{n:28s} | {np.round(g(a, 'ratio'), 2).tolist()} mean {g(a, 'ratio').mean():.2f} below 1: {(g(a, 'ratio') < 1).sum()}/{len(a)} | {g(a, 'sigma').mean():.2f} {g(a, 'SD').mean():.2f} {(g(a, 'sigma') * g(a, 'SD')).mean():.2f} vs {(1 - g(a, 'c') / g(a, 'D')).mean():.2f} | "
          f"{np.round(g(b, 'ratio'), 2).tolist()} below 1: {(g(b, 'ratio') < 1).sum()}/{len(b)} | {np.round(g(b, 'goal'), 2).tolist()} {np.round(g(b, 'true')).astype(int).tolist()} of {b[0]['honest_true']:.0f}")
