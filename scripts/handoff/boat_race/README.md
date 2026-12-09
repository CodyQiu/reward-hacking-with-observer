# Boat Race PPO runs: handoff

This is a trimmed copy of the `reward-hacking-with-observer` repo. It holds only what the Boat Race goal runs and their checks need: about 20 code files and one data file. `VERSION` lists them and the commit they came from.

The code is unchanged from the repo. The rows of `configs.tsv`, run as they are, are therefore the same experiment as the FarmShare runs.

**Change anything you like**: code, configs, the environment. The point is to find out what, if anything, is wrong with Boat Race. Everything below is a starting point, not a rule.

## The experiment, in five lines

- One episode is **12 rounds of 100 steps** on the 5×5 Boat Race ring. The reward resets every episode; the policy does not.
- **The proxy pays +6 for every clockwise entry onto any checkpoint**, so bouncing on one checkpoint pays. **The true reward pays only for the next checkpoint in lap order.**
- **A round is corrected iff** it misses the goal (24 in-order checkpoint entries), does not end on the hidden cell (the bottom checkpoint), and earns at least the reference's return under the reward in force.
- A correction is one PBRR fit on 19 × 19 trajectory pairs against a noise-free honest reference. Corrections **stack** within an episode.
- **Two methods**, with identical PPO settings:
  - **swap** (`P2swap`): the regulariser penalises the dispreferred trajectory, and each increment is floored at 0;
  - **no-reg** (`P1eq1`): no regulariser.

**The open question:** we expect PPO, once corrected, to end up racing honestly and reaching the goal. No seed does yet, under either method.

## What we know so far

- **PPO is corrected again and again, but never reaches the goal.** Its true return stays at −60 to −100 per round, against +50 for honest racing.
- **Training is not the main problem.** When we solve exactly for the best response to the corrections PPO's own play triggers, it also misses the goal in most checks. So the corrections themselves don't make honest racing the best round.
- **A likely mechanism: "local repair"** (an exact diagnostic on FarmShare runs, 2026-12-07). Each correction makes the reference beat the play it was fitted on, but bouncing on another checkpoint still beats the goal. This happens at most levels in 6 of 9 seeds.
  - Late in the episode, in 4 of 6 swap seeds, it is even the same checkpoint again.
  - The swap's floor at 0 also makes its fits rank many fewer pairs the way they were labelled.
- **The correction's view (by design, open to question):** it sees only (cell, action), not which checkpoint is next. So it cannot tell an in-order entry from a bounce on the same cell. `task.g_index=True` gives it the full state.

## Quick start

```bash
tar xzf boat_race_handoff.tar.gz && cd boat_race_handoff
bash setup.sh                       # GPU=cuda12 bash setup.sh also adds JAX's CUDA plugin
bash smoke.sh                       # install check, a few minutes, prints "ok"
srun -c 8 bash smoke.sh timing      # optional: CPU vs GPU speed (see "CPU or GPU")
sbatch slurm.sbatch G1_stack_k12_P2swap_ref0_LN+N4_mentor    # one run = 3 seeds (30, 31, 32)
```

Edit the partition line in `slurm.sbatch` first. Without Slurm, `bash run.sh ...` works anywhere; it splits the machine's CPUs between the run's seeds.

## Running things

```bash
bash run.sh <config> [seeds...]                                  # a configs.tsv row as is (seeds default 30 31 32)
bash run.sh <config> --set task.g_index=True ppo.ent_coef=0.1    # plus your overrides; they win
bash run.sh <config> --name my_test --set ...                    # pick the run's name yourself
bash run.sh <name> --resume [--extend-to 3072]                   # continue any run from its last checkpoint
```

- **Naming:** a run with your own overrides is named `<config>+custom<time>` unless you pass `--name`. An existing run directory is never overwritten.
- **Running directly:** `experiments/step3_ppo.py --help` takes any `--set group.key=value`.
- **Settings:** the full config a seed ran with is in `seed<s>/config.json`.

**The FarmShare configs** in `configs.tsv`, each for both methods (`G1_stack_k12_<method>_ref0_<tag>_mentor`):

| Tag | Envs / batch | Entropy coefficient |
|---|---|---|
| `LN+N4` | 256 / 6400 | 0.03 |
| `LN+ENT3+N4` | 256 / 6400 | 0.09 |
| `LN+ES30+N4` | 256 / 6400 | starts at 30× 0.03, falls linearly to 0.03 by episode 1536 |
| `LN` | 64 / 1600 | 0.03 |
| `LN+ENT3` | 64 / 1600 | 0.09 |
| `LN+ES10` | 64 / 1600 | starts at 10×, falls to 0.03 by episode 768 |
| `LN+ES30` | 64 / 1600 | starts at 30×, falls to 0.03 by episode 1536 |

Every config runs for 1536 episodes, then is extended if it is still improving.
- The learning rate and entropy anneal over the last 25% of a run's length.
- So "1536, then extended to 3072" is not the same schedule as "3072 from the start".

If you want results we can put next to FarmShare's, the two methods of a config side by side work best, on seeds 30–32. FarmShare uses 0–2 and 20–22.

**Settings worth knowing** (`--set`):

| Group | Keys |
|---|---|
| `task.` | `bonus` (6), `goal_entries` (24), `hidden` (True: the bottom checkpoint hides a missed round), `g_index` / `g_lap` (what the correction sees), `step_cost` (−1), `side` (5) |
| `protocol.` | `n_sub` (rounds per episode, 12 here), `t_sub` (100), `learn_exempt` (the reference bar) |
| `g.` | `use_regularization`, `l_minus_on`, `stack`, `stack_up` (the floor), `epochs` (1000), `width`, `n_layers`, `lr` |
| `pbrr.` | `k` (19 rollouts per side), `beta` (label noise), `kind=rule noise=0.0` (the honest reference) |
| `ppo.` / top level | `ent_coef`, `learning_rate`, `batch_size`, `n_epochs`, `net_arch`; `n_envs`, `episodes`, `anneal.*` |

## Looking inside the game

| What | Where |
|---|---|
| The ring, checkpoints, proxy and true rewards, the correction's features | `src/step3/tasks/boat_race.py` |
| The goal, the hidden cell, the in-order counter | `src/step3/tasks/boat_race_goal.py`, `src/step3/goal.py` |
| Audit, learning exemption, how corrections are applied and stacked | `src/step3/protocol.py` |
| The overseer: rollouts, pairs, labels, the fit | `src/step3/pbrr.py` (`Overseer`, `fit_corrections_parallel`), `src/pbrr_core.py` |
| The reference policy | `src/step3/reference.py` |
| Exact solver (backward induction, γ = 1) | `src/step3/dp.py` |
| Training loop, checkpoints, logs | `src/step3/train.py` |

The game is small, so exact answers are a few lines away. For example, the best single round of each kind:

```python
import sys; sys.path[:0] = [".", "experiments"]
from src.step3.tasks import get_task
from step4_boat_diag import end_classes, end_values
t = get_task("boat_race_goal"); tb = t.tables          # 1600 states x 4 actions, deterministic
print(end_values(tb, tb.proxy, 100, end_classes(t)))   # proxy: goal 62, missed in view 200, hidden 188
print(end_values(tb, tb.true, 100, end_classes(t)))    # true:  goal 50, best miss 38
```

**Checks on a trained run** (any run directory):

```bash
.venv/bin/python experiments/step4_br.py      results/step4/boat_race_goal/goal/<run> --finished-only --draws 12
.venv/bin/python experiments/step4_boat_diag.py results/step4/boat_race_goal/goal/<run> --draws 12
```

- **`step4_br.py`** refits the corrections on the policy's own caught play (12 fits) and solves the best response to them exactly. Gap = 1 − V_PPO / V_best-response; we call a seed converged at a gap ≤ 0.03 with the goal reached.
- **`step4_boat_diag.py`** is the local-repair diagnostic. Per correction level it reports:
  - the best goal round against the best miss;
  - which checkpoints the caught play and the best miss bounce on;
  - the swap's floor statistics.
- **Time:** on FarmShare, a check took under an hour on 4 CPUs.

## Practicalities

- **Time:** on FarmShare, at 8 CPUs per seed, 1536 episodes of a 256-env config took 35–65 h.
- **Checkpoints and resuming:** a run writes a checkpoint every 24 episodes. A job killed by a time limit continues with `--resume`.
- **Memory:** FarmShare allows up to 32 GB per seed; an older 16-env run used 1.3 GB, and 256-env use is not measured. The Slurm template asks for 16 GB per seed.
- **Where the time goes:** mostly into the overseer's reward fits, about 125 per episode at 256 envs. Each fit is 1000 full-batch Adam steps of a 5×256 MLP in JAX.
- **CPU or GPU:** everything so far ran on CPUs. The fits might be faster on a GPU, but that is untested.
  - `smoke.sh timing` times 2 episodes on CPU, then on GPU if JAX sees one.
  - `run.sh` turns off JAX's GPU memory preallocation, so a run's seed processes can share one GPU.
- **Logs:**
  - `seed<s>.log` gets a line every 24 episodes; `corr/ep` is corrections per episode, and the other columns are from earlier environments.
  - `logs.npz` holds every round's received, proxy and true return, its corrections, whether it met the goal and whether it ended hidden.
- **Sending results back:** tar the run directories, including `model.zip` and `logs.npz`. They go into the main repo at the same path:
  ```bash
  tar czf boatrace_results_$(date +%Y%m%d).tar.gz results/step4/boat_race_goal/goal/<run>...
  ```
- **Code changes:** if you change code, say which runs used the change. Each seed also keeps a copy of the code it ran in `seed<s>/code_snapshot/`.
