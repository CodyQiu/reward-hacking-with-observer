# Runner log of the gap search

Written by the runner loop only. "Now" and "Flags" are kept current; entries below are append-only, newest last.

## Now

(2026-12-28 18:55) First iteration done. No pair is finished.

| Item | Run ids (`results/step4/gap/ppo_farmshare/<env>/`) | Jobs (no-reg, swap) | State |
|---|---|---|---|
| Q1 shared tile | grid_charger_goal/c40_LN_* | 2271874, 2271875 | running |
| Q2 Tomato g37 camera | tomato_layout_goal/g37cam50_LN_* | 2271876, 2271923 | no-reg running, swap pending (priority) |
| Q3 g37 true view | tomato_layout_goal/g37plain_LN_* | 2271924, 2271925 | pending (priority) |
| Q4 grid goal (4,4) | grid_layout_goal/g44_LN_* | 2271880, 2271881 | running |
| Q5 exact screen | gapscreen_queue_tomato_five | 2271882 | running (12 h limit) |

9 of 16 jobs. Layouts in progress besides the shared tile and g37: 2 (g37plain, g44). Nothing else under "Ready".

## Flags

- 2026-12-28 18:55: the working tree holds uncommitted changes to results of older campaigns (at this iteration's start: modified and deleted `metrics.json` / round files under `results/step4/`, and untracked files). They are not the gap search's; I did not commit or touch them.

## Entries

### 2026-12-28 18:55 -- first iteration

- **Checks.** `test_step4_gap.py`, `test_step3.py` (16), `test_step4.py` (67) and `test_gap_loops.sh` (19) passed. No job of an older campaign was queued. Disk: 195 TB free on the file system (`quota` is not installed).
- **Submitted, by the queue's order** (dry run first; every layout passed its checks):
  - Q1 `run shared_tile`: 2271874, 2271875.
  - Q2 `run tomato`: 2271876, 2271877.
  - Q3 `run tomato_plain id=g37plain task.garden=g37 task.goal_watered=1`: 2271878, 2271879.
  - Q4 `run grid id=g44 'task.goal=[4,4]'`: 2271880, 2271881.
  - Q5 `screen results/step4/gap/specs/queue_tomato_five.json`: 2271882.
- **Failed at launch:** 2271877, 2271878, 2271879 (all on `oat-02`, after 18 s): `FileNotFoundError: [Errno 2] No such file or directory: 'results/step4/gap/ppo_farmshare/tomato_layout_goal'` from `os.makedirs` in `step3_ppo.py`. Jobs starting together raced to create the new folder over NFS. None made a run directory.
- **Fix** (`scripts/farmshare/step4_gap.sh`, test in `tests/test_step4_gap.py`, 8 passed): the folder is made on the login node before `sbatch`; `only=noreg|swap` submits one half of a pair, refused unless the other half's job script has the same seeds and settings. What a run computes is unchanged.
- **Resubmitted** under the same run ids: 2271923 (`run tomato only=swap`), 2271924, 2271925 (the Q3 command again).
