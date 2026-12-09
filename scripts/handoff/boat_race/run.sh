#!/bin/bash
# Train one run (all its seeds, one process each) into results/step4/boat_race_goal/goal/<name>/seed<s>/.
#   bash run.sh <config> [seeds...]                      a row of configs.tsv as is; seeds default to 30 31 32
#   bash run.sh <config> [seeds...] --set k=v ...        the same config plus your own overrides (they win); the run is
#                                                        named <config>+custom<time> unless you give --name
#   bash run.sh <config> --name my_test --set task.g_index=True
#   bash run.sh <name> --resume [--extend-to 3072]      continue a run (any name) from its last checkpoint
# Any existing run's directory is never overwritten: a new run with a taken name refuses to start.
# The run's CPUs (its affinity mask, e.g. a Slurm allocation) are split evenly between its seeds.
set -euo pipefail
cd "$(dirname "$0")"
[[ $# -ge 1 ]] || { sed -n 2,9p "$0"; exit 1; }
[[ -x .venv/bin/python ]] || { echo "no .venv: run setup.sh first" >&2; exit 1; }
id=$1; shift
resume=(); seeds=(); mine=(); name=""
while (( $# )); do
  case $1 in
    --resume) resume+=(--resume); shift ;;
    --extend-to) resume+=(--extend-to "$2"); shift 2 ;;
    --name) name=$2; shift 2 ;;
    --set) shift; while (( $# )) && [[ $1 != --* ]]; do mine+=("$1"); shift; done ;;
    *) seeds+=("$1"); shift ;;
  esac
done
(( ${#seeds[@]} )) || seeds=(30 31 32)
sets=()
if (( ${#resume[@]} )); then
  name=$id                                           # a resume keeps the run's own config (overrides.json)
else
  line=$(awk -F'\t' -v id="$id" '$1 == id {print $2}' configs.tsv)
  [[ -n $line ]] || { echo "unknown config $id; the configs are the first column of configs.tsv" >&2; exit 1; }
  read -ra sets <<< "$line"
  sets+=(${mine[@]+"${mine[@]}"})
  [[ -z $name && ${#mine[@]} -gt 0 ]] && name="$id+custom$(date +%m%d-%H%M%S)"
  name=${name:-$id}
  echo "run $name: ${sets[*]}"
fi
export STEP3_MULTI_CPU=1                            # each seed gets its own equal slice of the CPUs
export XLA_PYTHON_CLIENT_PREALLOCATE=false          # several seed processes can then share one GPU
exec .venv/bin/python -u experiments/step3_ppo.py --env boat_race_goal --run-id "$name" --seeds "${seeds[@]}" \
  --results-dir results/step4/boat_race_goal/goal ${sets[@]+--set "${sets[@]}"} ${resume[@]+"${resume[@]}"} \
  --hypothesis "Boat Race goal on the mentor's cluster: $name"
