#!/bin/bash
# Submit one step3_ppo.py run (all its seeds) on the Stanford NLP "next" partition (the mentor's cluster), from the repo root:
#   NODES=next5 CPUS_PER_SEED=16 bash scripts/next/submit.sh <hours> --env ... --run-id ... --results-dir ... --seeds 0 1 2 --set ...
# The job runs a frozen copy of src/ and experiments/ (logs/code/<hash>, results/ and .venv linked), so later edits
# to the checkout cannot reach a queued or resumed job, and it refuses to start on a stale NFS view of that copy.
# CODE=<hash> reuses an earlier copy (a resume); DEPENDENCY=<jobid> starts after that job succeeded. Prints "<jobid> <hash>".
set -euo pipefail
cd "$(dirname "$0")/../.."
HOURS=$1; shift
CPS=${CPUS_PER_SEED:-16}; n=0; on=0; run=run
args=("$@")
for ((i = 0; i < ${#args[@]}; i++)); do
  a=${args[i]}
  [[ $a == --run-id ]] && run=${args[i+1]}
  if [[ $a == --* ]]; then on=0; [[ $a == --seeds ]] && on=1; continue; fi
  (( on )) && n=$((n + 1))
done
(( n > 0 )) || { echo "need --seeds" >&2; exit 1; }
sum() { (cd "$1" && find src experiments -name '*.py' | LC_ALL=C sort | xargs cat | md5sum | cut -c1-12); }
H=${CODE:-$(sum .)}; C=logs/code/$H
if [[ ! -d $C ]]; then
  mkdir -p "$C"; find src experiments -name '*.py' | cpio -pdm --quiet "$C"
  for l in results .venv docs; do ln -s "$PWD/$l" "$C/$l"; done
fi
mkdir -p logs/slurm
job=logs/slurm/${run}_$(date +%m%d-%H%M%S)_$RANDOM.sh
{
  echo "#!/bin/bash"
  echo "cd $PWD/$C || exit 1"
  echo "for t in \$(seq 40); do h=\$(find src experiments -name '*.py' | LC_ALL=C sort | xargs cat | md5sum | cut -c1-12); [[ \$h == $H ]] && break; sleep 3; done"
  echo "[[ \$h == $H ]] || { echo 'stale source'; exit 1; }"
  echo "export STEP3_MULTI_CPU=1 PYTHONDONTWRITEBYTECODE=1"
  printf 'exec '; printf '%q ' .venv/bin/python -u experiments/step3_ppo.py "${args[@]}"; echo
} > "$job"
id=$(sbatch --parsable ${DEPENDENCY:+--dependency=afterok:$DEPENDENCY} ${NODES:+--nodelist=$NODES} --account=next --partition=next \
  --job-name="$run" --cpus-per-task=$((CPS * n)) --mem=$((12 * n))G --no-requeue --time="${HOURS}:00:00" \
  --output="logs/slurm/${run}_%j.out" "$job")
echo "$id $H"
