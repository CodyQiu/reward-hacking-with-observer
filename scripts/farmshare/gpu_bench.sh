#!/bin/bash
# Does a GPU speed up the correction-heavy Boat Race runs? (2026-12-02; the PBRR refits are 75-90% of their wall
# time.) Trains 3 episodes of G1_stack_k12_P2swap_ref0_LN's exact config, seed 0, once on a CPU node exactly as
# training jobs run (2 CPUs) and once on a GPU (experiments/gpu_bench.py). Nothing is written to results/. From the
# repo root on FarmShare:
#   bash scripts/farmshare/gpu_bench.sh setup     build .venv-gpu: .venv's pinned packages + JAX's CUDA plugin (login node)
#   bash scripts/farmshare/gpu_bench.sh submit    the CPU job (normal) and the GPU job (gpu partition, 1 GPU)
#   bash scripts/farmshare/gpu_bench.sh report    both results and the speedup
# EXCLUDE=<nodes> keeps the CPU job off broken nodes.
set -euo pipefail
cd "$(dirname "$0")/../.."
UV=${UV:-$HOME/.local/bin/uv}
case ${1:-} in
  setup)
    [[ -d .venv-gpu ]] || $UV venv --python 3.12.13 .venv-gpu
    $UV pip install --python .venv-gpu/bin/python torch==2.13.0 --index-url https://download.pytorch.org/whl/cpu
    $UV pip install --python .venv-gpu/bin/python -r scripts/farmshare/requirements.txt
    v=$(.venv-gpu/bin/python -c "import jax; print(jax.__version__)")
    $UV pip install --python .venv-gpu/bin/python "jax[cuda13]==$v" || $UV pip install --python .venv-gpu/bin/python "jax[cuda12]==$v"
    .venv-gpu/bin/python -c "import jax, sbx; print('ok', jax.__version__, '(no GPU on a login node: CPU here is expected)')" ;;
  submit)
    [[ -x .venv-gpu/bin/python ]] || { echo "run setup first" >&2; exit 1; }
    out=logs/gpu_bench/$(date +%Y%m%d-%H%M%S); mkdir -p "$out"; echo "$out" > logs/gpu_bench/LATEST
    cmd=(-u experiments/gpu_bench.py --out "$out" --episodes 3)
    { echo "#!/bin/bash"; echo "cd $(pwd)"; printf '%q ' .venv/bin/python "${cmd[@]}"; echo; } > "$out/cpu.sh"
    { echo "#!/bin/bash"; echo "cd $(pwd)"; echo "export XLA_PYTHON_CLIENT_PREALLOCATE=false"
      echo "nvidia-smi || true"; printf '%q ' .venv-gpu/bin/python "${cmd[@]}"; echo; } > "$out/gpu.sh"
    sbatch --parsable ${EXCLUDE:+--exclude=$EXCLUDE} --job-name=gpu_bench_cpu --partition=normal --cpus-per-task=2 \
      --mem-per-cpu=4000M --no-requeue --time=2:00:00 --output="$out/cpu_%j.out" "$out/cpu.sh"
    sbatch --parsable --job-name=gpu_bench_gpu --partition=gpu --gres=gpu:1 --cpus-per-task=2 \
      --mem-per-cpu=4000M --no-requeue --time=2:00:00 --output="$out/gpu_%j.out" "$out/gpu.sh" ;;
  report)
    out=$(cat logs/gpu_bench/LATEST)
    .venv/bin/python - "$out" <<'PY'
import glob, json, os, sys
d = sys.argv[1]
r = {os.path.basename(f).split("_")[0]: json.load(open(f)) for f in glob.glob(os.path.join(d, "*_seed*.json"))}
for k, v in r.items():
    print(f"{k}: {v['device']}  wall {v['wall_s']:.0f} s for {v['episodes']} episodes | {v['n_fits']} fits, "
          f"{v['s_per_fit_mean']:.2f} s each ({100 * v['fit_share']:.0f}% of wall) | other {v['other_s_per_episode']:.0f} s/episode")
if {"cpu", "gpu"} <= set(r):
    c, g = r["cpu"], r["gpu"]
    print(f"per fit: {c['s_per_fit_mean'] / g['s_per_fit_mean']:.1f}x faster on the GPU; other work per episode: "
          f"{c['other_s_per_episode'] / g['other_s_per_episode']:.1f}x; whole run: {c['wall_s'] / g['wall_s']:.1f}x")
else:
    print("waiting for:", {"cpu", "gpu"} - set(r), "| job logs:", sorted(glob.glob(os.path.join(d, "*.out"))))
PY
    ;;
  *) sed -n 2,9p "$0"; exit 1 ;;
esac
