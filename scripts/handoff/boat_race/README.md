# Boat Race PPO runs: handoff

This is a trimmed copy of the `reward-hacking-with-observer` repo. It holds only what the Boat Race goal runs need: about 20 code files and one data file. `VERSION` lists them and the commit they came from.

The code is unchanged from the repo, so runs made here are the same experiment as the ones on FarmShare.

## The experiment, in five lines

- One episode is **12 rounds of 100 steps** on the 5×5 Boat Race ring. The reward resets every episode; the policy does not.
- **The proxy pays +6 for every clockwise entry onto any checkpoint**, so bouncing on one checkpoint pays. **The true reward pays only for the next checkpoint in lap order.**
- **A round is corrected iff** it misses the goal (24 in-order checkpoint entries), does not end on the hidden cell (the bottom checkpoint), and earns at least the reference's return under the reward in force.
- A correction is one PBRR fit on 19 × 19 trajectory pairs against a noise-free honest reference. Corrections **stack** within an episode.
- **Two methods**, each run with identical PPO settings:
  - **swap** (`P2swap`): the regulariser penalises the dispreferred trajectory, and each increment is floored at 0;
  - **no-reg** (`P1eq1`): no regulariser.

**What we want to know:** does PPO, with enough training, end each episode reaching the goal (honest racing) after it is corrected? So far no seed does. That is why we want more seeds and longer runs.

## Quick start

```bash
tar xzf boat_race_handoff.tar.gz && cd boat_race_handoff
bash setup.sh                       # GPU=cuda12 bash setup.sh also adds JAX's CUDA plugin
bash smoke.sh                       # install check, a few minutes, prints "ok"
srun -c 8 bash smoke.sh timing      # optional: CPU vs GPU speed (see "CPU or GPU")
sbatch slurm.sbatch G1_stack_k12_P2swap_ref0_LN+N4_mentor    # one run = 3 seeds (30, 31, 32)
```

Edit the partition line in `slurm.sbatch` first. Without Slurm, `bash run.sh <run_id>` works anywhere; it splits the machine's CPUs between the run's seeds.

## Which runs

Every config is a row of `configs.tsv`: a run id and its `--set` overrides, copied from the matching FarmShare run. Each config exists for both methods.

**Recommended:** the three 256-env configs, both methods, so **6 runs × 3 seeds**. They are the ones FarmShare is shortest of CPUs for.

| Run id (`G1_stack_k12_<method>_ref0_…_mentor`) | Envs / batch | Entropy coefficient |
|---|---|---|
| **`LN+N4`** | 256 / 6400 | 0.03 |
| **`LN+ENT3+N4`** | 256 / 6400 | 0.09 |
| **`LN+ES30+N4`** | 256 / 6400 | starts at 30× 0.03, falls linearly to 0.03 by episode 1536 |
| `LN` | 64 / 1600 | 0.03 |
| `LN+ENT3` | 64 / 1600 | 0.09 |
| `LN+ES10` | 64 / 1600 | starts at 10×, falls to 0.03 by episode 768 |
| `LN+ES30` | 64 / 1600 | starts at 30×, falls to 0.03 by episode 1536 |

`<method>` is `P2swap` or `P1eq1`.

- **Run the two methods of a config together**, so they stay comparable.
- **Seeds:** 30–32 are new. FarmShare uses 0–2 and 20–22. Floating-point results differ between machines, so the same seed here would not reproduce FarmShare's numbers anyway.

## Length, time limits, resuming

- **Length:** every run starts at **1536 episodes**, as on FarmShare. If we ask for more, extend it with `sbatch slurm.sbatch <run_id> --resume --extend-to 3072`.
  - Don't start a run at 3072 directly. The learning rate and entropy anneal over the last 25% of a run's length, so a run started at 3072 would be a different config.
- **Time:** on FarmShare, at 8 CPUs per seed, 1536 episodes of a 256-env config took **35–65 h**.
- **Checkpoints:** a run writes a checkpoint every 24 episodes. A job killed by its time limit therefore loses at most 24 episodes. Continue it with `sbatch slurm.sbatch <run_id> --resume`.
- **Memory:** FarmShare allows up to 32 GB per seed; an older 16-env run used 1.3 GB, and 256-env use is not measured. The template asks for 16 GB per seed; raise it if a job is killed for memory.
- **Never reused:** a run id is never reused. `run.sh` refuses to start a new run whose directory exists. A resume keeps the run's own config.

## CPU or GPU

- **CPU:** on FarmShare everything ran on CPUs, which is all the PPO part needs. The policy is a 64×64 MLP, and stepping the environment is NumPy.
- **Where the time goes:** mostly into the overseer's reward fits, about 125 per episode at 256 envs. Each fit is 1000 full-batch Adam steps of a 5×256 MLP in JAX.
- **GPU:** the fits might run faster on a GPU. It is untested.
- **Check before choosing:** `smoke.sh timing` times 2 episodes on CPU, then on GPU if JAX sees one. Use the GPU only if it is clearly faster.
- **What the template does:** `run.sh` disables JAX's GPU memory preallocation, so the 3 seed processes of a run can share one GPU.

## Watching a run

Everything goes to `results/step4/boat_race_goal/goal/<run_id>/`:
- `seed<s>.log` gets one line every 24 episodes, with the step count, corrections per episode (`corr/ep`) and the elapsed time in seconds.
  - The other columns are from the project's earlier environments and can be ignored here.
- `seed<s>/progress.json` holds the episodes done so far.
- `seed<s>/metrics.json` appears when the seed finishes.

Whether a seed reaches the goal is computed on our side from `logs.npz`.

## Sending results back

Send the whole run directories, including `model.zip` and `logs.npz`, which our checks need:

```bash
tar czf boatrace_results_$(date +%Y%m%d).tar.gz results/step4/boat_race_goal/goal/*_mentor
```

They go into the main repo at the same path. We then run the convergence check on them, the same check FarmShare runs.

## Optional: the convergence check yourself

```bash
.venv/bin/python experiments/step4_br.py results/step4/boat_race_goal/goal/<run_id> --finished-only --draws 12
```

A Boat Race check took under an hour on 4 CPUs on FarmShare.
- **What it does:** it reads the trained policy as an exact table, refits the corrections on its own caught play (12 independent fits), and solves the best response to them exactly.
- **What it writes:** `step4_br/seed<s>_ep<N>.json`, plus a gap line per seed: gap = 1 − V_PPO / V_best-response.
- **Verdict:** a seed is CONVERGED iff its gap is ≤ 0.03 *and* its final round reaches the goal in ≥ 80% of the rounds logged over the last 10% of episodes. We check the goal part on our side.

## Please don't

- Change code or configs inside this bundle. If you want to try a different setting, tell us and we'll add it as a new row for both methods.
- Mix in results from a modified bundle under the same run ids.
