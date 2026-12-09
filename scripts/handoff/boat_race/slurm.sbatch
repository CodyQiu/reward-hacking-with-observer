#!/bin/bash
# One run (3 seeds) per job, 8 CPUs per seed. From this directory:
#   sbatch slurm.sbatch <run_id>                     new run, seeds 30 31 32
#   sbatch slurm.sbatch <run_id> --resume            after a time limit: continues from the last checkpoint
#   sbatch slurm.sbatch <run_id> --resume --extend-to 3072
# Edit the partition (and the GPU line, only if `smoke.sh timing` showed the GPU is faster).
#SBATCH --job-name=boatrace
#SBATCH --cpus-per-task=24
#SBATCH --mem=48G
#SBATCH --time=48:00:00
#SBATCH --output=boatrace_%j.out
##SBATCH --partition=CHANGE_ME
##SBATCH --gres=gpu:1
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
bash run.sh "$@"
