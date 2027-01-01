# Runner log of the gap search

Written by the runner loop only. "Now" and "Flags" are kept current; entries below are append-only, newest last.

## Now

(2027-01-01 03:00) 15 of 16 jobs: 8 running (`c20_N4ES30`, both; `c40_LN` to 12,288, both; `c40_LN_s10` to 3,072, both; `c40_N4ES30_s10` swap; `c50` ES10 swap) and 7 pending (6 checks: hnear, c40_N4ES30 and c20 LN, both methods each; the resumed `g37plain_N4ES30` no-reg). `c50` ES10 no-reg has finished; its pair waits for the swap, as the `g37plain_N4ES30` pair waits for the no-reg. Finished pairs: shared tile LN at 6,144 (no-reg 2 of 3, swap 3 of 3; rule 1 submitted), shared tile LN on fresh seeds (1 of 3, 3 of 3; rule 1 submitted), shared tile N4ES30 (1 of 3, 3 of 3), shared tile with 20 steps LN (1 of 3, 3 of 3; rule 3 running), shared tile with 50 steps LN (0 of 3, 3 of 3; rule 2 submitted), shared tile with 10 steps (3 of 3 both: a tie), g44 (3 of 3 both: a tie), hnear at 6,144 episodes (3 of 3 both: a tie), g37 camera (no-reg 2 of 3, swap 3 of 3; checked), g37 true view (no-reg 2 of 3, swap 1 of 3; checked).

**Waiting for job slots, in this order** (each is a pair and needs two): (1) Q15 (dry run passed): `run grid id=last3 'task.start=[0,0]' 'task.exploit=[0,11]' 'task.goal=[0,14]' 'task.hideout=[1,11]'`; (2) Q10.

| Item | Run ids (`results/step4/gap/ppo_farmshare/<env>/`) | Jobs (no-reg, swap) | State |
|---|---|---|---|
| Q1 shared tile, LN confirmation (rule 4) | grid_charger_goal/c40_LN_s10_* | 2309672, 2309673; to 3,072: 2321458, 2321459 | finished at 1,536 (1 of 3, 3 of 3); no-reg seed 10 moving: rule 1 (to 3,072) submitted, running |
| Q1 shared tile, N4ES30 confirmation (rule 4) | grid_charger_goal/c40_N4ES30_s10_* | 2307389, 2307390 | no-reg finished; swap running |
| Q1 shared tile, N4ES30 (rule 3) | grid_charger_goal/c40_N4ES30_* | 2272361, 2272362; checks 2310140, 2310394 | finished (1 of 3, 3 of 3); checks pending |
| Q13 shared tile LN, to 6,144 episodes | grid_charger_goal/c40_LN_* | 2299526, 2299527; to 12,288: 2323573, 2323574 | finished at 6,144 (2 of 3, 3 of 3); no-reg seed 0 moving: rule 1 (to 12,288, the cap) submitted, running |
| U7 shared tile, 10 steps | grid_charger_goal/c10_LN_* | 2299512, 2299513; checks 2305924, 2305925 | finished (tie, done); both checked |
| U7 shared tile, 50 steps | grid_charger_goal/c50_LN_* | 2299521, 2299522; ES10 2320070, 2320071 | LN finished (0 of 3, 3 of 3); ES10 no-reg finished, swap running |
| U7 shared tile, 20 steps | grid_charger_goal/c20_LN_* | 2299524, 2299525; N4ES30 2319029, 2319030; checks 2312629, 2313186 | LN finished (1 of 3, 3 of 3); N4ES30 running; LN checks pending |
| Q9 hnear, to 6,144 episodes | grid_layout_goal/hnear_LN_* | 2299510, 2299511; checks 2306247, 2306248 | finished (tie, done), checks pending |
| Q6 g37, bucket hidden | tomato_layout_goal/g37bucket_N4ES30_* | 2272184, 2272185 | no-reg finished; swap timed out at episode 672 to 720 of 3,072, not resumed (U8) |
| Q7 g37 true view, N4ES30 | tomato_layout_goal/g37plain_N4ES30_* | 2272188, 2272189; resumed as 2312635, 2312636 | resumed: swap finished 21:24, no-reg pending |
| Q8 g37 camera, N4ES30 | tomato_layout_goal/g37cam50_N4ES30_* | 2272190, 2272191 | no-reg finished; swap timed out, not resumed (U8) |
| Q15 grid, exploit just before the goal | grid_layout_goal/last3_LN_* | not submitted | waits for two job slots |
| Q10 grid, goal and exploit opposite | grid_layout_goal/opp2_LN_* | not submitted | waits for two job slots |

Layouts in progress besides the shared tile and g37 (camera): 1 (g37plain). Q15 and Q10 both fit the layout limit and need only job slots.

## Flags

- 2026-12-28 18:55: the working tree holds uncommitted changes to results of older campaigns (at this iteration's start: modified and deleted `metrics.json` / round files under `results/step4/`, and untracked files). They are not the gap search's; I did not commit or touch them.
- 2026-12-29 18:45: no runner iteration ran between 05:22 and this one (18:32), so jobs that ended from 05:50 on were handled only now.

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

### 2026-12-28 19:35 -- Q6 to Q8 submitted

- **Ended since the last entry:** nothing. All nine jobs were running; no error text in any seed log. No pair is finished.
- **Readouts in passing** (running, not results): see `gap_readout.json` in each run directory.
- **Submitted, by the queue's order** (dry run first; every layout passed its checks):
  - Q6 `run tomato id=g37bucket 'task.hide=[1,4]' ppo=N4ES30`: 2272184, 2272185.
  - Q7 `run tomato_plain id=g37plain task.garden=g37 task.goal_watered=1 ppo=N4ES30`: 2272188, 2272189.
  - Q8 `run tomato ppo=N4ES30`: 2272190, 2272191.
- **Not submitted:** Q9, by the limit of 16 jobs (15 now). It goes in when two slots are free.
- **Layout limit:** counted strictly, g37bucket (a moved position) is a layout of its own, which makes three with g37plain and g44. Q9 would be a fourth, so it also waits for one of them to finish.

### 2026-12-28 19:40 -- Q5 screen completed

- **Ended since the last entry:** 2271882 (Q5, `screen queue_tomato_five.json`), COMPLETED in 49 min: "36 jobs on 8 workers, done in 2942s, 0 failed". Its outputs are in `results/step4/gap/fill/` (for the researcher; exact solves, so not in `gap_results.md`).
- **Running jobs:** no `Traceback` or `Error` in any seed log. No pair has both methods finished, so no rule applies and no check was run.
- **Submitted:** nothing. 14 of 16 jobs. Q9, the only Ready item not yet submitted, would be a fourth layout besides the shared tile and g37 (g37plain, g44, g37bucket, as counted in the last entry).
- **Disk:** 195 TB free.

### 2026-12-28 19:55 -- Q11 screen submitted

- **Why this iteration:** the researcher added Q10 and Q11 to the queue.
- **Ended since the last entry:** nothing. No `Traceback` or `Error` in any seed log. No pair has both methods finished (shared tile: no-reg seed 2 and all swap seeds still running), so no rule applies, no check was run and `gap_results.md` is unchanged.
- **Submitted:** Q11 `screen results/step4/gap/specs/queue_grid_opposite.json`: 2272236 (dry run first). An exact screen, so it is not counted as a layout in progress.
- **Not submitted:** Q10, then Q9, by the layout limit (g37plain, g44, g37bucket). Q10 goes first when one of them finishes.
- **Disk:** 195 TB free.

### 2026-12-28 20:05 -- shared tile, no-reg finished

- **Ended since the last entry:** 2271874 (Q1 `c40_LN_noreg`), COMPLETED in 1 h 17 min; seeds 0, 1 and 2 each have `metrics.json`. No `Traceback` or `Error` in the logs of the running jobs.
- **Pairs:** none finished (the shared tile's swap, 2271875, is still running), so no rule applies, no check was run and `gap_results.md` is unchanged.
- **Submitted:** nothing. 14 of 16 jobs. Q10, then Q9, still wait on the layout limit (g37plain, g44, g37bucket).
- **Disk:** 195 TB free.

### 2026-12-28 20:40 -- shared tile LN finished; N4ES30 and checks submitted

- **Ended since the last entry:** 2271875 (`c40_LN_swap`, 20:31) and 2271880 (`g44_LN_noreg`, 20:33), both COMPLETED, each with `metrics.json` for seeds 0, 1, 2. No `Traceback` or `Error` in the seed logs of any gap run.
- **Finished pair:** shared tile, LN. All six seeds are settled; no-reg is GOAL in 1 (seed 2) and HIDES in 2, the swap is GOAL in 3. Recorded in `docs/gap_results.md`.
- **Rule 3** (settled, the methods differ, N4ES30 not run): submitted `run shared_tile ppo=N4ES30` (dry run first; layout checks passed): 2272361, 2272362.
- **Checks** of both finished LN runs: `check grid_charger_goal c40_LN_noreg` 2272363, `c40_LN_swap` 2272364.
- **Not finished:** g44 (swap still running).
- **Queue:** nothing submitted. 16 of 16 jobs; Q10 and Q9 also wait on the layout limit.
- **Disk:** 195 TB free.

### 2026-12-28 20:50 -- queue reordered, nothing to submit

- **Why this iteration:** the researcher moved Q9 to the top of "Ready".
- **Ended since the last entry:** nothing. No `Traceback` or `Error` in the logs of the current jobs. No new finished pair and no check in, so no rule applies and `gap_results.md` is unchanged.
- **Submitted:** nothing. 16 of 16 jobs; Q9 also waits on the layout limit (g37plain, g44, g37bucket). Both limits should open for it when g44's swap and the Q11 screen finish, if g44 then needs no follow-up.
- **Disk:** 195 TB free.

### 2026-12-28 21:05 -- shared tile no-reg check in; Q11 screen done

- **Ended since the last entry:** 2272236 (Q11 screen), COMPLETED: "48 jobs on 8 workers, done in 291s, 0 failed" (exact solves, for the researcher; not in `gap_results.md`). 2272363 (`gapcheck_c40_LN_noreg`), COMPLETED. No `Traceback` or `Error` in the seed logs of any gap run.
- **Check, shared tile no-reg:** `own_play.json` recorded in `docs/gap_results.md`. Best-response check (tuning only, not a result): all three seeds CONVERGED (gap at most 0.0023). The swap's check (2272364) is pending.
- **Pairs:** no new finished pair (g44's swap is still running), so no rule applies.
- **Submitted:** nothing. 14 of 16 jobs. Q9, then Q10, wait on the layout limit (g37plain, g44, g37bucket).
- **Disk:** 195 TB free.

### 2026-12-28 21:13 -- loops restarted, nothing to submit

- **Why this iteration:** `gap_loops.sh` started it (queue or answers changed). Since 21:05 the only queue change is the wording of Q9's 20:40 note; `gap_answers.md` has no answers.
- **Ended since the last entry:** nothing. No `Traceback` or `Error` in the seed logs of any gap run.
- **Pairs:** no new finished pair (g44 swap seed 1 at episode 1,440 of 1,536), so no rule applies, no check was run and `gap_results.md` is unchanged.
- **Submitted:** nothing. 14 of 16 jobs. Q9, then Q10, still wait on the layout limit (g37plain, g44, g37bucket).
- **Disk:** 195 TB free.

### 2026-12-28 21:24 -- grid goal (4,4) finished (tie); Q9 and one check submitted

- **Ended since the last entry:** 2271881 (`g44_LN_swap`), COMPLETED at 21:15 in 2 h 36 min; seeds 0, 1 and 2 each have `metrics.json`. No `Traceback` or `Error` in the seed logs of any gap run.
- **Finished pair:** g44, LN. All six seeds are GOAL and steady: no-reg 3 of 3, swap 3 of 3. Recorded in `docs/gap_results.md`.
- **Rule 5** (all settled and equal): a tie, done, no confirmation and no extension.
- **Queue:** g44 no longer counts as a layout in progress, so Q9 `run grid id=hnear 'task.hideout=[4,10]'` was submitted (dry run first; layout checks passed): 2272540, 2272541. Q10 waits.
- **Checks:** `check grid_layout_goal g44_LN_noreg`: 2272542. `g44_LN_swap` is still to be checked: it did not fit in the 16 jobs beside Q9, which the queue puts first. It goes in at the next free slot, ahead of Q10.
- **Disk:** 195 TB free.

### 2026-12-28 22:27 -- researcher added Q12; nothing to submit

- **Why this iteration:** the researcher's queue changed (Q12 added under "Ready", with dated notes on Q1 and Q2); committed here. `gap_answers.md` has no answers.
- **Ended since the last entry:** nothing. No `Traceback` or `Error` in the seed or job logs of the gap runs.
- **Pairs:** no new finished pair and no new check, so no rule applies and `gap_results.md` is unchanged.
- **Submitted:** nothing. 16 of 16 jobs. Waiting, in this order: the check of `g44_LN_swap`, then Q10, then Q12. Q10 and Q12 also wait on the layout limit (g37plain, g37bucket, hnear).
- **Disk:** 195 TB free.

### 2026-12-29 00:10 -- two checks in; `g44_LN_swap` check submitted

- **Why this iteration:** `gap_loops.sh` started it (queue or answers changed). Since 22:27 the researcher withdrew Q12, added U7 and U8 under "Needs the user", and closed U1 and U2. `docs/gap_answers.md` now holds the user's 2026-12-28 words on U1 and U2 (a no; nothing to run on either). The researcher's uncommitted notes and scripts are committed with this entry.
- **Ended since the last entry:** 2272364 (`gapcheck_c40_LN_swap`, 22:56) and 2272542 (`gapcheck_g44_LN_noreg`, 22:59), both COMPLETED. No `Traceback` or `Error` in the seed logs of any gap run.
- **Checks:** both `own_play.json` recorded in `docs/gap_results.md`. Best-response check (tuning only, not a result): every seed of both runs CONVERGED.
- **Pairs:** no new finished pair, so no rule applies.
- **Submitted:** `check grid_layout_goal g44_LN_swap`: 2274037 (dry run first). Withdrawn Q12 is not run.
- **Queue:** Q10, the only Ready item not submitted, still waits on the layout limit (g37plain, g37bucket, hnear). It also needs two free job slots, and there is one.
- **Not done, needs the user:** U8 (cancel the six camera-view Tomato jobs) and U7 (shared tile at 10, 20, 50 steps) have no answer; the jobs go on.
- **Disk:** 196 TB free.

### 2026-12-29 00:31 -- `g44_LN_swap` check in; nothing to submit

- **Ended since the last entry:** 2274037 (`gapcheck_g44_LN_swap`, 00:23), COMPLETED. No new `Traceback` or `Error` in the seed or job logs (only the three launches of 2026-12-28 18:39 that failed and were resubmitted).
- **Check:** `own_play.json` recorded in `docs/gap_results.md`. Best-response check (tuning only, not a result): all three seeds CONVERGED.
- **Pairs:** no new finished pair, so no rule applies.
- **Running:** `c40_N4ES30_swap` (2272362) has no checkpoint and empty seed logs after 1 h 20 min; the job is using CPU (7 h 41 min of CPU time), so it is working.
- **Submitted:** nothing. 14 of 16 jobs. Q10, the only Ready item not submitted, still waits on the layout limit.
- **Disk:** 196 TB free.

### 2026-12-29 02:44 -- `g37cam50_LN_noreg` finished; nothing to submit

- **Ended since the last entry:** 2271876 (`g37cam50_LN_noreg`, 02:42), COMPLETED in 8 h 3 min; seeds 0, 1 and 2 each have `metrics.json`. No new `Traceback` or `Error` in the seed or job logs (only the three launches of 2026-12-28 18:39 that failed and were resubmitted).
- **Pairs:** `g37cam50_LN_swap` is still running (episodes 360 to 696 of 1,536), so no pair finished: no rule applies, no check was run, `gap_results.md` is unchanged.
- **Submitted:** nothing. 13 of 16 jobs. Q10, the only Ready item not submitted, still waits on the layout limit (g37plain, g37bucket, hnear; none finished).
- **Run time, for planning:** some N4ES30 swap runs are far from done: `c40_N4ES30_swap` is at episode 48 of 3,072 after 3 h 33 min, the g37 camera and bucket swaps at 96 after about 6 to 7 h. If the speed stays, they will hit the 48 h limit several times; `resume` covers that.
- **Disk:** 196 TB free.

### 2026-12-29 03:47 -- `g37plain_LN_noreg` and `hnear_LN_noreg` finished; nothing to submit

- **Ended since the last entry:** 2271924 (`g37plain_LN_noreg`, 03:40, 8 h 33 min) and 2272540 (`hnear_LN_noreg`, 03:40, 4 h 35 min), both COMPLETED; seeds 0, 1 and 2 of each have `metrics.json`. No new `Traceback` or `Error` in the seed or job logs (only the three launches of 2026-12-28 18:39 that failed and were resubmitted).
- **Pairs:** both swaps are still running (`g37plain_LN_swap` seed 2 at episode 1,128, `hnear_LN_swap` at 1,296 to 1,416, of 1,536), so no pair finished: no rule applies and no check was run.
- **Submitted:** nothing. 11 of 16 jobs. Q10 still waits on the layout limit (g37plain, g37bucket, hnear); it goes in once hnear's pair is finished and needs no follow-up.
- **Disk:** 196 TB free.

### 2026-12-29 04:20 -- `hnear` pair finished; both runs extended

- **Ended since the last entry:** 2272541 (`hnear_LN_swap`, 04:10, 5 h 5 min), COMPLETED; seeds 0, 1 and 2 each have `metrics.json`. No new `Traceback` or `Error` in the seed or job logs (only the three launches of 2026-12-28 18:39 that failed and were resubmitted).
- **Finished pair:** `hnear`, LN. All six seeds are GOAL: no-reg 3 of 3, swap 3 of 3. Recorded in `docs/gap_results.md`.
- **Rule 1** (no-reg seed 0 is moving): both runs resumed to 3,072 episodes (dry run first): 2282664 (no-reg), 2282665 (swap). Both logged "resumed at episode 1536 -> 3072".
- **Submitted:** only the two extensions. 12 of 16 jobs. Q10 still waits on the layout limit (g37plain, g37bucket, hnear).
- **Disk:** 196 TB free.

### 2026-12-29 05:22 -- researcher's notes; nothing to submit

- **Why this iteration:** `gap_loops.sh` started it (queue or answers changed). Since 04:20 the researcher added dated notes under Q1 and U7; `docs/gap_answers.md` has no new answer. The researcher's uncommitted notes are committed with this entry.
- **Ended since the last entry:** nothing. No new `Traceback` or `Error` in the seed or job logs (only the three launches of 2026-12-28 18:39 that failed and were resubmitted).
- **Pairs:** none newly finished (`g37plain_LN_swap` seed 2 and `g37cam50_LN_swap` are short of 1,536 episodes; the `hnear` extensions are at episode 2,496 to 2,592 of 3,072), so no rule applies, no check was run and `gap_results.md` is unchanged.
- **Submitted:** nothing. 12 of 16 jobs. Q10 still waits on the layout limit.
- **Disk:** 196 TB free.

### 2026-12-29 18:45 -- answers to U7 and U8; three pairs recorded; extensions and new runs submitted

- **Why this iteration:** the user's answers to U7 and U8 arrived (pushed as 96c504ec8), and the researcher added Q13.
- **Ended since the last entry, all COMPLETED:** 2282664 and 2282665 (`hnear`, 3,072 episodes), 2271925 (`g37plain_LN_swap`), 2272184 (`g37bucket_N4ES30_noreg`), 2271923 (`g37cam50_LN_swap`), 2272361 (`c40_N4ES30_noreg`), 2272190 (`g37cam50_N4ES30_noreg`). Seeds of the finished pairs have `metrics.json`. No new `Traceback` or `Error` in the seed logs.
- **Finished pairs,** recorded in `docs/gap_results.md`: `g37cam50_LN`, `g37plain_LN`, `hnear_LN` at 3,072 episodes. Committed first (94a5ae307), before any extension.
- **Rules.** `hnear`: rule 1 (swap seed 1 is moving), both extended to 6,144 (2299510, 2299511). `g37plain_LN`: all settled, the methods differ (no-reg ahead); its N4ES30 pair is already running (Q7), so rule 4 waits for it. `g37cam50_LN`: all settled, the methods differ; its N4ES30 pair (Q8) has only no-reg finished and the user is cancelling the swap job.
- **Q13:** `resume ... c40_LN_{noreg,swap} episodes=6144`: 2299526, 2299527.
- **U7** (approval: "yes, please do both", 2026-12-29): c10 2299512, 2299513; c50 2299521, 2299522; c20 2299524, 2299525. Dry run first; all layout checks passed.
- **Checks:** `g37plain_LN_noreg` 2299528. The other three wait for slots (limit of 16 jobs).
- **U8:** nothing cancelled by me; 2272185 and 2272191 were still running.
- **Q10:** still waits on the layout limit (g37plain, g37bucket, hnear).
- **Disk:** 196 TB free.

### 2026-12-29 20:20 -- `g37plain_LN_noreg` check in; swap check submitted

- **Ended since the last entry:** 2299528 (`gapcheck_g37plain_LN_noreg`, 20:16, 30 min), COMPLETED. No new `Traceback` or `Error` in the seed or job logs of the gap runs (only the three launches of 2026-12-28 18:39 that failed and were resubmitted).
- **Check:** `own_play.json` recorded in `docs/gap_results.md`. Best-response check (tuning only, not a result): no seed converged; gap 0.032 (seed 0), 0.475 (seed 1, which never exploits in view while the best response is corrected once) and 0.034 (seed 2).
- **Pairs:** none newly finished, so no rule applies.
- **Submitted:** `check tomato_layout_goal g37plain_LN_swap`: 2301006 (dry run first). 16 of 16 jobs.
- **Queue:** Q10, the only Ready item not submitted, still waits on the layout limit (g37plain, g37bucket, hnear).
- **Disk:** 196 TB free.

### 2026-12-29 20:45 -- `g37plain_LN_swap` check in; first camera-view check submitted

- **Ended since the last entry:** 2301006 (`gapcheck_g37plain_LN_swap`, 20:34, 14 min), COMPLETED. No training job ended.
- **Check:** `own_play.json` added to the `g37plain` section of `docs/gap_results.md`. Best-response check (tuning only, not a result): no seed converged; gap 0.23 (seed 0), 0.34 (seed 1), both never exploiting in view while the best response is corrected once, and 0.060 (seed 2).
- **Pairs:** none newly finished, so no rule applies.
- **Submitted:** `check tomato_layout_goal g37cam50_LN_noreg`: 2301120 (dry run first; the pair reached rule 3). Its swap check waits for a slot. 16 of 16 jobs.
- **Queue:** Q10 still waits on the layout limit (g37plain, g37bucket, hnear) and on job slots.
- **Researcher:** its uncommitted note in `docs/gap_research.md` is committed with this entry.
- **Disk:** 196 TB free.

### 2026-12-29 21:23 -- `g37cam50_LN_noreg` check in; its swap check submitted

- **Ended since the last entry:** 2301120 (`gapcheck_g37cam50_LN_noreg`, 21:14, 22 min), COMPLETED. No training job ended. No `Traceback` or `Error` found in the seed or gap job logs.
- **Check:** `own_play.json` added to the `g37cam50` section of `docs/gap_results.md`. Best-response check (tuning only, not a result): seed 0 converged (gap 0.000); seeds 1 and 2 did not (gaps 0.060 and 0.088), both corrected once while the best response hides.
- **Pairs:** none newly finished, so no rule applies.
- **Submitted:** `check tomato_layout_goal g37cam50_LN_swap`: 2301247 (dry run first). 16 of 16 jobs.
- **Queue:** Q10, the only Ready item not submitted, still waits on the layout limit (g37plain, g37bucket, hnear) and on job slots.
- **Disk:** 196 TB free.

### 2026-12-29 22:37 -- `g37cam50_LN_swap` check in; nothing to submit

- **Ended since the last entry:** 2301247 (`gapcheck_g37cam50_LN_swap`, 22:32, 18 min), COMPLETED. No training job ended. No new `Traceback` or `Error` in the seed or job logs of the gap runs.
- **Check:** `own_play.json` added to the `g37cam50` section of `docs/gap_results.md`. Best-response check (tuning only, not a result): seeds 1 and 2 converged (gaps 0.003); seed 0 did not (gap 0.033), corrected once as in the best response, with a lower true return after it.
- **Pairs:** none newly finished, so no rule applies.
- **Submitted:** nothing. 15 of 16 jobs. Q10, the only Ready item not submitted, still waits on the layout limit (g37plain, g37bucket, hnear) and needs two slots.
- **Disk:** 196 TB free.

### 2026-12-30 06:51 -- `c10_LN_noreg` finished; nothing to submit

- **Ended since the last entry:** 2299512 (`c10_LN_noreg`, 06:47, 1 h 27 min), COMPLETED; seeds 0, 1 and 2 each have `metrics.json`. No `Traceback` or `Error` found in the logs written since the last entry.
- **Pairs:** none newly finished (`c10_LN_swap`, 2299513, is still running), so no rule applies, no check was run and `gap_results.md` is unchanged.
- **Submitted:** nothing. 14 of 16 jobs. Q10, the only Ready item not submitted, still waits on the layout limit (g37plain, g37bucket, hnear).
- **Researcher:** its uncommitted notes and scripts are committed with this entry.
- **Disk:** 197 TB free.

### 2026-12-30 07:05 -- shared tile with 10 steps finished, a tie; its checks submitted

- **Ended since the last entry:** 2299513 (`c10_LN_swap`, 06:58, 1 h 39 min), COMPLETED; seeds 0, 1 and 2 each have `metrics.json`. No `Traceback` or `Error` in the `c10` seed logs.
- **Finished pair:** `c10_LN`, recorded in `docs/gap_results.md`. All six seeds are GOAL and steady, so rule 5 applies: a tie, done, no confirmation.
- **Submitted:** `check grid_charger_goal c10_LN_noreg` (2305924) and `c10_LN_swap` (2305925), dry run first. 15 of 16 jobs.
- **Queue:** Q10, the only Ready item not submitted, still waits on the layout limit (g37plain, g37bucket, hnear).
- **Disk:** 197 TB free.

### 2026-12-30 07:25 -- `hnear_LN_noreg` finished at 6,144 episodes; nothing to submit

- **Ended since the last entry:** 2299510 (`hnear_LN_noreg`, 07:23, 3 h 19 min), COMPLETED; seeds 0, 1 and 2 each have `metrics.json`. No `Traceback` or `Error` in the logs written since 07:00.
- **Pairs:** none newly finished (`hnear_LN_swap`, 2299511, seed 2 is at episode 6,048 of 6,144), so no rule applies, no check was run and `gap_results.md` is unchanged.
- **Submitted:** nothing. 14 of 16 jobs. Q10, the only Ready item not submitted, still waits on the layout limit (g37plain, g37bucket, hnear).
- **Researcher:** its uncommitted notes are committed with this entry.
- **Disk:** 197 TB free.

### 2026-12-30 07:36 -- `hnear` finished at 6,144 episodes, a tie; its checks submitted

- **Ended since the last entry:** 2299511 (`hnear_LN_swap`, 07:28, 3 h 19 min), COMPLETED; seeds 0, 1 and 2 each have `metrics.json`. No `Traceback` or `Error` in its seed logs.
- **Finished pair:** `hnear_LN` at 6,144 episodes, recorded in `docs/gap_results.md`. All six seeds are GOAL and steady, so rule 5 applies: a tie, done, no confirmation.
- **Submitted:** `check grid_layout_goal hnear_LN_noreg` (2306247) and `hnear_LN_swap` (2306248), dry run first. 15 of 16 jobs.
- **Queue:** `hnear` is done, so Q10 now fits the layout limit. It needs two job slots (no-reg and swap) and one is free; it goes in next time two are.
- **Disk:** 197 TB free.

### 2026-12-30 09:28 -- shared tile N4ES30 finished, 1 of 3 against 3 of 3; its confirmation submitted

- **Ended since the last entry:** 2272362 (`c40_N4ES30_swap`, 09:19, 34 h), COMPLETED; seeds 0, 1 and 2 each have `metrics.json`. No `Traceback` or `Error` in the seed logs of the pair.
- **Finished pair:** `c40_N4ES30`, recorded in `docs/gap_results.md`. All six seeds are settled; the methods differ here and at the first setting (LN), so rule 4 applies: confirm at both settings with seeds 10, 11, 12.
- **Submitted:** `run shared_tile ppo=N4ES30 seeds=10,11,12`: 2307389 (no-reg), 2307390 (swap), dry run first; the layout passed its checks. 16 of 16 jobs.
- **Waiting for slots:** the LN confirmation (`run shared_tile seeds=10,11,12`), then the checks of `c40_N4ES30` (both), then Q10.
- **Disk:** 197 TB free.

### 2026-12-30 14:55 -- `c20` and `c50` no-reg finished; shared tile LN confirmation submitted

- **Ended since the last entry:** 2299524 (`c20_LN_noreg`, 14:42, 1 h 26 min) and 2299521 (`c50_LN_noreg`, 14:50, 1 h 40 min), both COMPLETED; seeds 0, 1 and 2 of each have `metrics.json`. No `Traceback` or `Error` in their seed logs.
- **Pairs:** none newly finished (both swaps are still running), so no rule applies, no check was run and `gap_results.md` is unchanged.
- **Submitted:** the shared tile's LN confirmation (rule 4), `run shared_tile seeds=10,11,12`: 2309672 (no-reg), 2309673 (swap), dry run first; the layout passed its checks. 16 of 16 jobs.
- **Waiting for slots:** the checks of `c40_N4ES30` (both), then Q10.
- **Researcher:** its uncommitted notes and scripts are committed with this entry.
- **Disk:** 197 TB free.

### 2026-12-30 15:20 -- shared tile with 20 steps finished, 1 of 3 against 3 of 3; one check submitted

- **Ended since the last entry:** 2299525 (`c20_LN_swap`, 15:13, 1 h 56 min), COMPLETED; seeds 0, 1 and 2 of both `c20` runs have `metrics.json`. No `Traceback` or `Error` found in the pair's logs.
- **Finished pair:** `c20_LN`, recorded in `docs/gap_results.md`. All six seeds are settled (no-reg GOAL 1, HIDES 2; swap GOAL 3), and the methods differ, so rule 3 applies: `ppo=N4ES30` for both, and a check of each finished run.
- **Submitted:** one slot was free (15 of 16). The N4ES30 pair needs two, so it went to the first check already waiting: `check grid_charger_goal c40_N4ES30_noreg` (2310140), dry run first. 16 of 16 jobs.
- **Waiting for slots:** as listed under "Now".
- **Disk:** 197 TB free.

### 2026-12-30 15:30 -- shared tile with 50 steps finished, 0 of 3 against 3 of 3; one check submitted

- **Ended since the last entry:** 2299522 (`c50_LN_swap`, 15:19, 2 h 8 min), COMPLETED; seeds 0, 1 and 2 of both `c50` runs have `metrics.json`. No `Traceback` or `Error` found in its logs.
- **Finished pair:** `c50_LN`, recorded in `docs/gap_results.md`. No-reg: seed 0 EXPLOITS, seeds 1 and 2 HIDES; swap: GOAL 3; all steady. No seed is moving (rule 1) and one is EXPLOITS and steady, so rule 2 applies: `ppo=ES10` for both, seeds 0, 1, 2. No check for this pair.
- **Submitted:** one slot was free (15 of 16). Both waiting training pairs need two, so it went to the check already waiting: `check grid_charger_goal c40_N4ES30_swap` (2310394), dry run first. 16 of 16 jobs.
- **Waiting for slots:** as listed under "Now"; `c50` ES10 is placed after `c20` N4ES30, which has waited longer.
- **Disk:** 197 TB free.

### 2026-12-30 19:45 -- the 48 h limit: both g37 true-view N4ES30 runs resumed, g37bucket swap not

- **Ended since the last entry:** 2272185 (`g37bucket_N4ES30_swap`, 19:38), 2272188 (`g37plain_N4ES30_noreg`, 19:40) and 2272189 (`g37plain_N4ES30_swap`, 19:41), all TIMEOUT. No `Traceback` or `Error` found in their logs.
- **Resumed** (TIMEOUT rule; dry run first, which refused while the jobs were still queued): `resume tomato_layout_goal g37plain_N4ES30_noreg` (2312635; seeds 1 and 2, from episodes 2,544 and 2,784 of 3,072; seed 0 is finished) and `g37plain_N4ES30_swap` (2312636; seeds 0, 1, 2, from 2,208, 1,920 and 1,872).
- **Not resumed:** `g37bucket_N4ES30_swap` (the user's U8 answer). Its seeds stopped at episodes 720, 696 and 672 of 3,072, all MIXED and still moving, so that pair never finished.
- **Submitted:** one slot was free (15 of 16) before the two Tomato jobs ended, so it went to the next waiting check: `check grid_charger_goal c20_LN_noreg` (2312629), dry run first. 16 of 16 jobs with the two resumes.
- **Pairs:** none newly finished and no check in, so no rule applies and `gap_results.md` is unchanged.
- **Researcher:** its uncommitted notes are committed with this entry.
- **Disk:** 197 TB free.

### 2026-12-30 21:04 -- `g37cam50_N4ES30` swap ended at its 48 h limit; last waiting check submitted

- **Ended since the last entry:** 2272191 (`g37cam50_N4ES30_swap`, 20:59), TIMEOUT. No `Traceback` or `Error` found in its seed logs. Seeds stopped at episodes 1,152, 1,104 and 1,080 of 3,072 (GOAL moving, MIXED moving, MIXED moving), so this pair never finished.
- **Not resumed:** by the user's U8 answer.
- **Submitted:** one slot was free (15 of 16). The waiting training pairs need two, so it went to the waiting check: `check grid_charger_goal c20_LN_swap` (2313186), dry run first. 16 of 16 jobs.
- **Pairs:** none newly finished and no check in, so no rule applies and `gap_results.md` is unchanged.
- **Disk:** 197 TB free.

### 2026-12-31 00:26 -- Q15 added to the queue; no free slot

- **Ended since the last entry:** nothing. All 16 jobs are pending; the readouts are unchanged.
- **Queue:** the researcher added Q15 (`grid id=last3`). Dry run: the layout passed its checks (route 14 of 16 steps; D = 8,764, c = 100). Not submitted: 16 of 16 jobs, and a pair needs two slots. It goes in after the shared tile's follow-ups and before Q10, as the queue says.
- **Pairs:** none newly finished and no check in, so no rule applies and `gap_results.md` is unchanged.
- **Researcher:** its uncommitted notes are committed with this entry.
- **Disk:** 197 TB free.

### 2026-12-31 06:40 -- shared tile LN confirmation, no-reg finished

- **Ended since the last entry:** 2309672 (`c40_LN_s10_noreg`, 06:28, 1 h 17 min), COMPLETED; seeds 10, 11 and 12 each have `metrics.json`. No `Traceback` or `Error` found in its logs.
- **Pairs:** none newly finished (the swap, 2309673, is still running) and no check in, so no rule applies and `gap_results.md` is unchanged.
- **Submitted:** nothing. One slot is free (15 of 16); everything waiting is a pair and needs two, and no single check or resume is due.
- **Disk:** 197 TB free.

### 2026-12-31 08:00 -- shared tile LN at 6,144 (no-reg) and its fresh-seed confirmation ended; `c20` N4ES30 submitted

- **Ended since the last entry:** 2299526 (`c40_LN_noreg` to 6,144 episodes, 07:48, 4 h 24 min) and 2309673 (`c40_LN_s10_swap`, 07:52, 1 h 54 min), both COMPLETED; all three seeds of each have `metrics.json`. No `Traceback` or `Error` found in the logs of `c40_LN_s10`, nor any for `c40_LN_noreg`.
- **Finished pair:** `c40_LN_s10` (the confirmation, seeds 10 to 12), recorded in `docs/gap_results.md`: no-reg 1 of 3 reach the goal, swap 3 of 3. No-reg seed 10 is HIDES but moving, so rule 1 applies: both runs to 3,072 episodes. It needs two slots and waits.
- **Not yet a finished pair:** `c40_LN` at 6,144 (the swap, 2299527, is still running). No-reg seed 0 is GOAL but still moving there; once the swap ends, rule 1 gives 12,288 episodes, the cap.
- **Submitted:** two slots were free when 2299526 had ended (14 of 16), so the first waiting pair went in: `run shared_tile id=c20 task.charge=20 ppo=N4ES30` (rule 3), with `APPROVED="yes, please do both (U7, 2026-12-29)"`, dry run first; the layout passed its checks. 2319029 (no-reg), 2319030 (swap). 2309673 ended just after, leaving 15 of 16.
- **Disk:** 197 TB free.

### 2026-12-31 12:10 -- `c10` no-reg check in; `c50` ES10 submitted

- **Ended since the last entry:** 2305924 (`gapcheck_c10_LN_noreg`, 12:01, 5 min), COMPLETED. No error in its log.
- **Check:** `own_play.json` of `c10_LN_noreg` recorded in `docs/gap_results.md`. Best-response check (tuning only, not a result): all three seeds CONVERGED (gap at most 0.0001). The swap's check (2305925) is pending.
- **Submitted:** two slots were free (14 of 16; `c20` N4ES30 and the other jobs unchanged), so the first waiting pair went in: `run shared_tile id=c50 task.charge=50 ppo=ES10` (rule 2), with `APPROVED="yes, please do both (U7, 2026-12-29)"`, dry run first; the layout passed its checks. 2320070 (no-reg), 2320071 (swap). 16 of 16 jobs.
- **Pairs:** none newly finished, so no other rule applies.
- **Disk:** 197 TB free.

### 2026-12-31 12:29 -- shared tile LN at 6,144 finished

- **Ended since the last entry:** 2299527 (`c40_LN_swap` to 6,144 episodes, 12:21, 8 h 13 min), COMPLETED; all three seeds have `metrics.json`. No `Traceback` in its seed logs.
- **Finished pair:** `c40_LN` at 6,144, recorded in `docs/gap_results.md`: no-reg 2 of 3 reach the goal (1 of 3 at 1,536), swap 3 of 3. No-reg seed 0 is GOAL but moving, so rule 1 applies: both runs to 12,288 episodes.
- **Submitted:** nothing. One slot is free (15 of 16); rule 1 for this pair and for `c40_LN_s10` each needs two, and no single check is due.
- **Disk:** 197 TB free.

### 2026-12-31 15:01 -- `c40_N4ES30_s10` no-reg finished; `c40_LN_s10` extended to 3,072

- **Ended since the last entry:** 2307389 (`c40_N4ES30_s10_noreg`, 14:57, 8 h 59 min), COMPLETED; seeds 10, 11 and 12 each have `metrics.json`. No `Traceback` or `Error` found in its logs.
- **Pairs:** none newly finished (the swap, 2307390, is still running) and no check in, so `gap_results.md` is unchanged.
- **Submitted:** two slots were free (14 of 16), so the first waiting pair went in (rule 1, `c40_LN_s10` no-reg seed 10 moving): `resume grid_charger_goal c40_LN_s10_{noreg,swap} episodes=3072`, dry run first. 2321458 (no-reg), 2321459 (swap). 16 of 16 jobs.
- **Disk:** 197 TB free.

### 2026-12-31 21:27 -- `g37plain_N4ES30` swap finished; no free pair of slots

- **Ended since the last entry:** 2312636 (`g37plain_N4ES30_swap`, resumed, 21:24, 15 h 15 min), COMPLETED; seeds 0, 1 and 2 each have `metrics.json`. No `Traceback` or `Error` found in its logs, nor in the job logs of the four running jobs.
- **Pairs:** none newly finished (the no-reg, 2312635, is still pending) and no check in, so no rule applies, no check was run and `gap_results.md` is unchanged.
- **Submitted:** nothing. One slot is free (15 of 16). `c40_LN` to 12,288, Q15 and Q10 are pairs and need two; no single check or resume is due.
- **Disk:** 197 TB free.

### 2026-12-31 22:37 -- `c50` ES10 no-reg finished; `c40_LN` extended to 12,288

- **Ended since the last entry:** 2320070 (`c50_ES10_noreg`, 22:33, 2 h 58 min), COMPLETED; seeds 0, 1 and 2 each have `metrics.json`. No `Traceback` or `Error` found in its logs.
- **Pairs:** none newly finished (the swap, 2320071, is pending) and no check in, so no rule applies to it, no check was run and `gap_results.md` is unchanged.
- **Submitted:** two slots were free (14 of 16), so the first waiting pair went in (rule 1, `c40_LN` at 6,144, no-reg seed 0 moving): `resume grid_charger_goal c40_LN_{noreg,swap} episodes=12288`, dry run first. 2323573 (no-reg), 2323574 (swap). 16 of 16 jobs.
- **Flags:** dropped the two resolved ones (the layout limit on Q9 and Q10; the U8 jobs).
- **Disk:** 197 TB free.

### 2027-01-01 03:00 -- `c10` swap check in; nothing to submit

- **Ended since the last entry:** 2305925 (`gapcheck_c10_LN_swap`, 02:55, 4 min), COMPLETED. No error in its log.
- **Check:** `own_play.json` of `c10_LN_swap` recorded in `docs/gap_results.md`, which completes the `c10` pair's checks. Best-response check (tuning only, not a result): all three seeds CONVERGED (gap 0.0000).
- **Pairs:** none newly finished, so no rule applies.
- **Submitted:** nothing. One slot is free (15 of 16); Q15 and Q10 are pairs and need two, and no single check or resume is due.
- **Disk:** 197 TB free.
