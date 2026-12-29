#!/bin/bash
# R / D of first corrections early in training, for many large logs at once (gap search, researcher, 2026-12-28). PPO logs only.
# For every seed: the median over copies of 100 x g_ref / D in episodes 0-50, 50-150 and 150-300. Reading stops at episode 300,
# so 50 MB logs (Boat Race) take a moment only.
#   bash experiments/research/first_corrections.sh <D> <run dir> [...]
D=$1; shift
for r in "$@"; do for f in "$r"/seed*/pbrr_rounds.csv; do
  awk -F, -v D="$D" 'NR>1 { if ($2>=300) exit; if ($4==1) print ($2<50)?1:($2<150)?2:3, 100*$15/D, $5 }' "$f" | sort -k1,1n -k2,2g |
  awk -v n="$(basename "$r") $(basename "$(dirname "$f")")" '{ w[$1]+=$3; k[$1]++; x[$1,k[$1]]=$2; y[$1,k[$1]]=$3 }
    END { printf "%-52s", n; for (p=1; p<=3; p++) { c=0; m="-"; for (i=1; i<=k[p]; i++) { c+=y[p,i]; if (c>=w[p]/2) { m=sprintf("%.2f", x[p,i]); break } } printf " %6s", m } print "" }'
done; done
