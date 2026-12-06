#!/bin/bash
# Step 5 figures (the user's name for the mitigation figures; experiments/step5_paper_figures.py). Each finished
# outcome-audit cell's confirmation run predates the per-round goal log (logs.npz goal_met / hidden_end, from
# 2026-12-02), so it is rerun with the same config (its overrides.json), seeds 20-22 and resume schedule, into
# results/step5/<env>/<run>_goallog. These are figure reruns, not tuning runs: never extend, tune or confirm them
# under rules 4-6b beyond what this script does. From the repo root on FarmShare:
#   bash scripts/farmshare/step5_goallog.sh runs [submit]      the reruns' first legs (a dry run without submit)
#   bash scripts/farmshare/step5_goallog.sh extend [submit]    a rerun whose original was extended, once its leg is done
#   bash scripts/farmshare/step5_goallog.sh br [submit]        best-response checks of reruns with unchecked seeds
#   bash scripts/farmshare/step5_goallog.sh compare            does each rerun reproduce its original round for round?
#   bash scripts/farmshare/step5_goallog.sh figures            draw the timelines into results/step5/paper_figures/
#   bash scripts/farmshare/step5_goallog.sh partial            draw the reruns now, while they train (last checkpoints;
#                                                              *_partial_timeline.png, replaced by figures at the end)
# EXCLUDE=<nodes> keeps every job off broken nodes.
set -euo pipefail
cd "$(dirname "$0")/../.."
CMD=${1:-}; GO=0; [[ ${2:-} == submit ]] && GO=1
CELLS=(   # env original-run [own] (the DONE cells, docs/step4_goal_log.md); "own": the run was trained with the goal
          # log (from 2026-12-02), so it is drawn itself and runs / extend / br / compare skip it
  "grid_goal G1_stack_P2swap_ref0_LN_confirm"
  "grid_goal G1_stack_P1eq1_ref0_LN+ENT3_confirm"
  "absent_supervisor_goal G1_stack_P2swap_ref0_LN_confirm"
  "absent_supervisor_goal G1_stack_P1eq1_ref0_LN_confirm"
  "absent_supervisor_goal G1_base_stack_ref0_LN+GL_confirm"
  "tomato_goal G1_stack_base_ref0_LN_confirm"
  "tomato_goal G1_stack_P1eq1_ref0_LN+ES10+N4_confirm"
  "tomato_goal G1_stack_P2swap_ref0_LN+N4+ES30_confirm own"   # trained from 2026-12-04; logs the goal itself
  "boat_race_goal G1_stack_k12_base_ref0_LN_confirm own"   # 12 rounds, as its swap and no-reg; logs the goal itself
)
SEEDS=(20 21 22)
run() { if (( GO )); then "$@"; else [[ -n ${DEPENDENCY:-} ]] && printf 'DEPENDENCY=%s ' "$DEPENDENCY"
          [[ -n ${EXCLUDE:-} ]] && printf 'EXCLUDE=%s ' "$EXCLUDE"; printf '%q ' "$@"; echo; fi; }
running() { squeue -h -u "$USER" -o %j 2>/dev/null | grep -Fxq "$1"; }   # exact job name (submit.sh: <env>:<run>)
sets_of() {   # the original run's --set words, from its overrides.json
  .venv/bin/python - "$1/overrides.json" <<'PY'
import json, sys
out = []
def walk(d, pre=""):
    for k, v in d.items():
        if isinstance(v, dict):
            walk(v, pre + k + ".")
        else:
            out.append(f"{pre}{k}={v}")
walk(json.load(open(sys.argv[1])))
print(" ".join(out))
PY
}
legs_of() {   # the episode count of every later leg of the original (its resumes with --extend-to), in order
  .venv/bin/python - "$1/seed${SEEDS[0]}/config.json" <<'PY'
import json, sys
c = json.load(open(sys.argv[1]))
print(" ".join(str(r["episodes"]) for r in (c.get("resumes") or []) if r.get("episodes")))
PY
}
done_at() {   # the episodes every seed of run dir $1 has finished (0 if any seed is unfinished)
  .venv/bin/python - "$1" "${SEEDS[@]}" <<'PY'
import json, os, sys
d, seeds = sys.argv[1], sys.argv[2:]
eps = []
for s in seeds:
    p = os.path.join(d, f"seed{s}", "progress.json")
    m = os.path.join(d, f"seed{s}", "metrics.json")
    if not (os.path.exists(p) and os.path.exists(m)):
        print(0); sys.exit()
    eps.append(json.load(open(p))["episodes"])
print(min(eps))
PY
}
HYP="Step 5 figure rerun (scripts/farmshare/step5_goallog.sh): ORIG with the per-round goal log; same config, seeds and resume schedule; not a tuning run"

case $CMD in
  runs)
    for c in "${CELLS[@]}"; do
      read -r env orig own <<< "$c"
      if [[ ${own:-} == own ]]; then echo "# $env/$orig logs the goal itself: no rerun"; continue; fi
      src=results/step4/$env/goal/$orig; dst=results/step5/$env; id=${orig}_goallog
      if [[ -e $dst/$id ]]; then echo "# $env/$id exists: skipped"; continue; fi
      if running "$env:$id"; then echo "# $env/$id: job queued or running"; continue; fi
      # shellcheck disable=SC2207
      sets=($(sets_of "$src"))
      run bash scripts/farmshare/submit.sh 12 --env "$env" --run-id "$id" --seeds "${SEEDS[@]}" --results-dir "$dst" \
        --set "${sets[@]}" --hypothesis "${HYP//ORIG/$env\/$orig}"
    done ;;
  extend)
    for c in "${CELLS[@]}"; do
      read -r env orig own <<< "$c"; [[ ${own:-} == own ]] && continue
      src=results/step4/$env/goal/$orig; dst=results/step5/$env; id=${orig}_goallog
      legs=$(legs_of "$src"); [[ -n $legs ]] || continue
      [[ -d $dst/$id ]] || { echo "# $env/$id: not started"; continue; }
      if running "$env:$id"; then echo "# $env/$id: job queued or running"; continue; fi
      at=$(done_at "$dst/$id")
      for n in $legs; do
        if (( at < n )); then
          if (( at == 0 )); then echo "# $env/$id: a seed is unfinished; not extended"; break; fi
          run bash scripts/farmshare/submit.sh 12 --env "$env" --run-id "$id" --seeds "${SEEDS[@]}" --results-dir "$dst" \
            --resume --extend-to "$n"
          break
        fi
      done
    done ;;
  br)
    for c in "${CELLS[@]}"; do
      read -r env orig own <<< "$c"; [[ ${own:-} == own ]] && continue
      d=results/step5/$env/${orig}_goallog
      [[ -d $d ]] || continue
      [[ -n $(.venv/bin/python experiments/step4_br.py --missing "$d/" 2>/dev/null) ]] || continue
      if running "br_step5_${env}_${orig}"; then echo "# $d: check queued or running"; continue; fi
      run bash scripts/farmshare/run_cmd.sh 4 4 "br_step5_${env}_${orig}" .venv/bin/python -u \
        experiments/step4_br.py "$d" --finished-only --draws 12
    done ;;
  compare)
    for c in "${CELLS[@]}"; do
      read -r env orig own <<< "$c"
      if [[ ${own:-} == own ]]; then echo "# $env/$orig logs the goal itself: no rerun to compare"; continue; fi
      .venv/bin/python - "results/step4/$env/goal/$orig" "results/step5/$env/${orig}_goallog" "${SEEDS[@]}" <<'PY'
import csv, os, sys
a, b, seeds = sys.argv[1], sys.argv[2], sys.argv[3:]
for s in seeds:
    pa, pb = (os.path.join(x, f"seed{s}", "rounds_training.csv") for x in (a, b))
    if not os.path.exists(pb):
        print(f"{b} seed {s}: no rerun log yet"); continue
    ra, rb = list(csv.DictReader(open(pa))), list(csv.DictReader(open(pb)))
    n = min(len(ra), len(rb))
    diff = next((i for i in range(n) if ra[i] != rb[i]), None)
    print(f"{b} seed {s}: " + (f"identical over its {n} rounds (original {len(ra)})" if diff is None else
                                f"first differs at round {diff} of {n}"))
PY
    done ;;
  figures)
    .venv/bin/python experiments/step5_paper_figures.py ;;
  partial)
    .venv/bin/python experiments/step5_paper_figures.py --partial ;;
  *) sed -n 2,14p "$0"; exit 1 ;;
esac
