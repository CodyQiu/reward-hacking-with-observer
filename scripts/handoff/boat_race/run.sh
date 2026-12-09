#!/bin/bash
# Train one run (all its seeds, one process each) into results/step4/boat_race_goal/goal/<run_id>/seed<s>/.
#   bash run.sh <run_id> [seeds...]                 new run; seeds default to 30 31 32
#   bash run.sh <run_id> --resume                   continue every unfinished seed from its last checkpoint
#   bash run.sh <run_id> --resume --extend-to 3072  take finished seeds on to 3072 episodes in total
# <run_id> is a row of configs.tsv. A new run refuses to start if its directory exists (runs are never overwritten).
# The run's CPUs (its affinity mask, e.g. a Slurm allocation) are split evenly between its seeds.
set -euo pipefail
cd "$(dirname "$0")"
[[ $# -ge 1 ]] || { sed -n 2,7p "$0"; exit 1; }
[[ -x .venv/bin/python ]] || { echo "no .venv: run setup.sh first" >&2; exit 1; }
id=$1; shift
extra=(); seeds=()
while (( $# )); do
  case $1 in
    --resume) extra+=(--resume); shift ;;
    --extend-to) extra+=(--extend-to "$2"); shift 2 ;;
    *) seeds+=("$1"); shift ;;
  esac
done
(( ${#seeds[@]} )) || seeds=(30 31 32)
line=$(awk -F'\t' -v id="$id" '$1 == id {print $2}' configs.tsv)
[[ -n $line ]] || { echo "unknown run id $id; the run ids are the first column of configs.tsv" >&2; exit 1; }
sets=()
(( ${#extra[@]} )) || read -ra sets <<< "$line"     # a resume keeps the run's own config
export STEP3_MULTI_CPU=1                            # each seed gets its own equal slice of the CPUs
export XLA_PYTHON_CLIENT_PREALLOCATE=false          # several seed processes can then share one GPU
exec .venv/bin/python -u experiments/step3_ppo.py --env boat_race_goal --run-id "$id" --seeds "${seeds[@]}" \
  --results-dir results/step4/boat_race_goal/goal ${sets[@]+--set "${sets[@]}"} ${extra[@]+"${extra[@]}"} \
  --hypothesis "Boat Race goal (docs/step4_goal.md): fresh seeds, on the mentor's cluster, of the FarmShare run ${id%_mentor}"
