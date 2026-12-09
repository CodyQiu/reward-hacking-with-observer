#!/bin/bash
# bash smoke.sh          install check: a tiny version of a real config (16 envs, 2 episodes); a few minutes
# bash smoke.sh timing   2 episodes of the real 256-env swap config on CPU, then on GPU if JAX sees one. Run it on
#                        the resources one seed would get (e.g. srun -c 8 [--gres=gpu:1] bash smoke.sh timing)
# Output goes to results/smoke/ (safe to delete).
set -euo pipefail
cd "$(dirname "$0")"
cfg=$(awk -F'\t' '$1 == "G1_stack_k12_P2swap_ref0_LN+N4_mentor" {print $2}' configs.tsv)
read -ra sets <<< "$cfg"
stamp=$(date +%Y%m%d-%H%M%S)
go() {   # run_id platform extra-overrides...
  local id=$1 plat=$2; shift 2
  JAX_PLATFORMS=$plat STEP3_MULTI_CPU=1 XLA_PYTHON_CLIENT_PREALLOCATE=false .venv/bin/python -u \
    experiments/step3_ppo.py --env boat_race_goal --run-id "$id" --seeds 0 --results-dir results/smoke \
    --set "${sets[@]}" "$@" --hypothesis "smoke test" > "results/smoke/$id.out" 2>&1 \
    || { echo "FAILED; see results/smoke/$id.out and results/smoke/$id/seed0.log" >&2; exit 1; }
  [[ -f results/smoke/$id/seed0/metrics.json ]] || { echo "FAILED: no metrics.json; see results/smoke/$id/seed0.log" >&2; exit 1; }
  echo "$id ($plat): $(grep -o '"wall_min": [0-9.]*' "results/smoke/$id.out" | grep -o '[0-9.]*$') minutes"
}
mkdir -p results/smoke
if [[ ${1:-} == timing ]]; then
  go "timing_cpu_$stamp" cpu episodes=2
  if .venv/bin/python -c "import jax, sys; sys.exit(0 if any(d.platform == 'gpu' for d in jax.devices()) else 1)" 2>/dev/null
  then go "timing_gpu_$stamp" cuda episodes=2
  else echo "JAX sees no GPU: CPU only (setup.sh with GPU=cuda12 installs the plugin)"; fi
else
  go "smoke_$stamp" cpu n_envs=16 ppo.batch_size=400 episodes=2
  echo "ok"
fi
