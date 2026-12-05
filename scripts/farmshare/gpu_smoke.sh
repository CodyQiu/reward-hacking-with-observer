#!/bin/bash
# Speed smoke (the user, 2026-12-04): how much faster is Boat Race training on a GPU, or with more CPU threads?
# About 80% of a Boat Race 12-round seed's time is PBRR refits (metrics.json pbrr_seconds / wall_seconds).
#
#   bash scripts/farmshare/gpu_smoke.sh setup              # once: builds .venv-gpu (CUDA jax). It needs ~6 GB: on
#                                                          # 2026-12-04 it filled the home quota and killed 4 jobs.
#                                                          # Check free space first; put it outside home if you can.
#   bash scripts/farmshare/gpu_smoke.sh submit [go]        # dry run; with "go": 4 jobs (SETTINGS="cpu2 cpu8" picks)
#   bash scripts/farmshare/gpu_smoke.sh report             # episodes per hour and seconds per refit, per setting
#
# Each job copies the FINISHED seed results/step4/boat_race_goal/goal/G1_stack_k12_P1eq1_ref0_LN/seed2 (3072
# episodes, 8 corrections per episode) to $SMOKE/<setting>/, outside the repo, and resumes the copy for 48 episodes
# (two checkpoints). The real run is only read. Settings:
#   cpu2  the production setting: one physical core, XLA single-threaded
#   cpu8  4 physical cores, XLA and BLAS threads on them (STEP3_MULTI_CPU=1)
#   cpu16 8 physical cores, the same
#   gpu   one GPU (.venv-gpu), 2 CPUs
# Results are timings only: a resume draws fresh streams, and floats differ across hardware.
set -euo pipefail
cd "$(dirname "$0")/../.."
SRC=results/step4/boat_race_goal/goal/G1_stack_k12_P1eq1_ref0_LN
SMOKE=${SMOKE:-$HOME/speed_smoke}
GPU_PARTITION=${GPU_PARTITION:-gpu}
EXTRA=48
CMD=${1:-}

case $CMD in
  setup)
    UV=${UV:-$HOME/.local/bin/uv}
    [[ -e .venv-gpu ]] && { echo ".venv-gpu exists"; exit 0; }
    $UV venv --python 3.12.13 .venv-gpu
    $UV pip install --python .venv-gpu/bin/python torch==2.13.0 --index-url https://download.pytorch.org/whl/cpu
    $UV pip install --python .venv-gpu/bin/python -r scripts/farmshare/requirements.txt
    $UV pip install --python .venv-gpu/bin/python "jax[cuda12]==$(.venv-gpu/bin/python -c 'import jax; print(jax.__version__)')"
    echo "check on a GPU node: srun -p $GPU_PARTITION --gres=gpu:1 -t 0:10:00 .venv-gpu/bin/python -c 'import jax; print(jax.devices())'"
    ;;
  submit)
    go=${2:-}
    [[ -f $SRC/seed2/metrics.json && -f $SRC/seed2/model.zip ]] || { echo "$SRC/seed2 is not a finished seed" >&2; exit 1; }
    n0=$(.venv/bin/python -c "import json; print(json.load(open('$SRC/seed2/progress.json'))['episodes'])")
    sinfo -s -p "$GPU_PARTITION" || { echo "no partition $GPU_PARTITION: set GPU_PARTITION (sinfo -s)" >&2; exit 1; }
    mkdir -p logs/slurm
    for setting in ${SETTINGS:-cpu2 cpu8 cpu16 gpu}; do
      dst=$SMOKE/$setting
      if [[ $setting == gpu ]] && ! .venv-gpu/bin/python -c "import importlib.metadata as m; m.version('jax-cuda12-plugin')" 2>/dev/null; then
        echo "# gpu: skipped, .venv-gpu has no CUDA jax (a CPU-jax run would time the CPU)"; continue
      fi
      [[ -e $dst ]] && { echo "# $dst exists: skipped (move it away to rerun)"; continue; }
      py=.venv/bin/python; sb=(--partition=normal --cpus-per-task=2); envs=""
      [[ $setting == cpu8 || $setting == cpu16 ]] && { sb=(--partition=normal --cpus-per-task=${setting#cpu})
                                                       envs="export STEP3_MULTI_CPU=1"; }
      [[ $setting == gpu ]] && { py=.venv-gpu/bin/python; sb=(--partition="$GPU_PARTITION" --gres=gpu:1 --cpus-per-task=2)
                                 envs="export XLA_PYTHON_CLIENT_PREALLOCATE=false"; }
      job=logs/slurm/speed_smoke_$setting.sh
      cat > "$job" <<EOF
#!/bin/bash
set -euo pipefail
cd $(pwd)
$envs
mkdir -p $dst/run
cp $SRC/overrides.json $dst/run/
cp -r $SRC/seed2 $dst/run/seed2
rm -f $dst/run/seed2/STOPPED
$py -c 'import jax; print("devices", jax.devices())'
$py -u experiments/step3_ppo.py --env boat_race_goal --run-id run --seeds 2 --results-dir $dst --resume --extend-to $((n0 + EXTRA))
EOF
      echo "sbatch ${sb[*]} --mem-per-cpu=4000M -t 6:00:00 --no-requeue ${EXCLUDE:+--exclude=$EXCLUDE} $job"
      [[ $go == go ]] && sbatch --parsable "${sb[@]}" --mem-per-cpu=4000M -t 6:00:00 --no-requeue \
        ${EXCLUDE:+--exclude=$EXCLUDE} --job-name="speed_smoke:$setting" --output="logs/slurm/speed_smoke_${setting}_%j.out" "$job"
    done
    [[ $go == go ]] || echo "# dry run: add 'go' to submit"
    ;;
  report)
    for setting in cpu2 cpu8 cpu16 gpu; do
      d=$SMOKE/$setting/run/seed2
      [[ -f $d/metrics.json ]] || { echo "$setting: not finished"; continue; }
      .venv/bin/python - "$d" "$setting" <<'EOF'
import csv, json, sys
d, setting = sys.argv[1], sys.argv[2]
m = json.load(open(f"{d}/metrics.json"))
cfg = json.load(open(f"{d}/config.json"))
r = cfg["resumes"][-1]
eps = r["episodes"] - r["at_episodes"]
rows = [x for x in csv.DictReader(open(f"{d}/pbrr_rounds.csv")) if float(x["episode"]) >= r["at_episodes"]]
fit = sum(float(x["seconds"]) for x in rows)
print(f"{setting}: {eps / (m['wall_seconds'] / 3600):.1f} episodes/h; {len(rows)} refits, "
      f"{fit / max(len(rows), 1):.2f} s each, {fit / m['wall_seconds']:.0%} of wall time")
EOF
    done ;;
  *) sed -n 2,16p "$0"; exit 1 ;;
esac
