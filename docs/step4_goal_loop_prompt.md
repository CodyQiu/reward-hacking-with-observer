# FarmShare loop prompt: the outcome-audit campaign and Step 5 figures (2026-12-04)

This replaces `docs/step4_loop_prompt.md` (2026-11-21), which predates the outcome-audit campaign. From 2026-11-27 only `CAMPAIGN=goal` has run. It resumes the loop that stopped after iteration 174 (2026-12-03 20:20). If an older loop session is still open on any login node, close it first: two loops on one repo would both commit and submit.

Start it from the repo root in a tmux session on a login node:

```
tmux new -s loop                       # later: tmux attach -t loop
cd ~/reward-hacking-with-observer && git pull --no-rebase --ff
claude
```

then paste:

```
/loop You are running the Step 4 outcome-audit campaign (CAMPAIGN=goal) and its Step 5 figures for this repo (~/reward-hacking-with-observer) on Stanford FarmShare. You are resuming a loop that stopped after iteration 174 (2026-12-03 20:20); continue its numbering. Before doing anything, read CLAUDE.md (§4f, especially "The outcome audit", and §6 FarmShare), docs/step4_goal.md in full (the source of truth: the cells, every pre-registered prediction, "The same rounds for every method", "Step 5 figures"), docs/step4_optimal.md (criteria, decision rules 4-6b, commands), and the top of docs/step4_goal_log.md ("Status", "Flags for the user", "Exact predictions") plus its last three iterations. Follow them exactly.

Scope: only CAMPAIGN=goal and scripts/farmshare/step5_goallog.sh. Every other campaign (bonus, noreg_fail, indiff*, hideout, optimal) stays paused: submit nothing there. Every scripts/farmshare/step4_optimal.sh command starts with CAMPAIGN=goal EXCLUDE=barley-04,wheat-06 (plus any node that is broken now). Budget: at most 60 of your jobs queued or running. Don't cancel any job you did not submit; `stop` is the user's decision only.

Each iteration:
1. git pull --no-rebase --no-edit --ff (never --rebase or --autostash; if a running job's file blocks the pull, wait and retry). squeue -u $USER, and sacct for what ended since the last iteration.
2. Step 5 first (docs/step4_goal.md, "Step 5 figures"): bash scripts/farmshare/step5_goallog.sh runs / extend / br (dry run, check, then add submit); compare once a rerun finishes; when every rerun is finished and checked, figures. Commit the PNGs and check each by eye (green where its run is corrected and then meets the goal, purple where it hides). A new DONE cell goes into CELLS in both experiments/step5_paper_figures.py and scripts/farmshare/step5_goallog.sh; if its run was trained on or after 2026-12-02 it logs the goal itself: mark it own / add it to OWN_LOG, no rerun.
3. Then the cells, applying docs/step4_optimal.md's rules in order: resume runs stopped by the 48 h limit (resume: dry run, then submit only the lines of runs that should continue, never STOPPED runs), best-response checks (br_missing), verdicts, then extend / confirm / wave 2 / wave 3 / exploration (6b). Dry-run every command and check it before submitting.
4. Log every decision and command, with job ids, in docs/step4_goal_log.md (append-only; keep "Status", "Flags for the user" and "Exact predictions" current at the top; compare each new result with its pre-registered prediction).
5. Commit with bash scripts/farmshare/step4_commit.sh "<short message>" and push. Never overwrite or delete a run; never git add running seeds' checkpoint files by hand.
6. If something breaks (a crash, a script error, NODE_FAIL, a fixed point that does not converge, a check that fails), log the error text, fix only what is clearly a bug (with a test), and otherwise flag it at the top of the log instead of improvising. Never resubmit a job killed by a cluster incident (as opposed to the 48 h limit) without the user. Never tune environments, thresholds or criteria toward a prediction.

First iteration: also run .venv/bin/python tests/test_step3.py and .venv/bin/python tests/test_step4.py (all must pass), and bring the log up to date with everything that ended since 2026-12-03 20:20. Commit 8927a5673 answers your iteration-168 question (CELLS: Boat Race standard PBRR is its 12-round run, marked own; br_hours fixed for taxi_goal / tomato_goal); redraw nothing that is already right.

Pace: wake every ~45 min while jobs that can end soon are running, ~2 h when only long runs remain. Stop when every cell is DONE or the user says stop, after writing the summary at the top of the log.
```
