# Queue of the gap search

Written by the researcher loop only; the runner reads it and reports in `docs/gap_runner_log.md` and `docs/gap_results.md`. Q1 to Q5 and U1 to U3 were written on 2026-12-28 before any of these runs existed; Q6 to Q9, U4 and U5 the same evening, before theirs. Predictions are never edited afterwards.

All commands start with `bash scripts/farmshare/step4_gap.sh`; add `submit` to submit. One `run` = no-reg and the swap, same settings, seeds 0, 1, 2. Follow-ups (longer, more exploration, fresh seeds) come from the runner's rules and are not listed here. S, σ, D and c are defined in `docs/step4_gap.md`.

## Ready

**Q6. Tomato, garden g37, camera view, with the bucket itself as the hidden cell, strongest exploration.** `run tomato id=g37bucket 'task.hide=[1,4]' ppo=N4ES30`
- What: Q2 with one position moved. The hidden cell is the bucket, as in the committed Tomato, instead of the cell below it.
- Why: in Q2 no-reg has not found hiding so far. Here it cannot miss it: an agent that stays on the bucket is hiding. So this tests what the characterization is really about, which of the two pays more once both are known. It goes straight to the strongest exploration because the committed Tomato swap reached the goal reliably only there: in 6 of 6 seeds, against 1 of 18 over the six other settings tried.
- Prediction: **a gap.** No-reg stays on the bucket in 3 of 3 (honest play after a correction pays about 0.8 times as much as hiding). The swap reaches the goal in at least 2 of 3.
- It would count against the explanation if no-reg reached the goal in 2 or more seeds, or if the swap's agents stayed on the bucket although honest play paid them more.

**Q7. Control for Q6: the same garden in the true view, strongest exploration.** `run tomato_plain id=g37plain task.garden=g37 task.goal_watered=1 ppo=N4ES30`
- What: Q3 at the setting Q6 uses. The bucket is hidden in both; only the view and the points per tomato differ.
- Why: at weaker exploration both methods may simply stay on the bucket, which would look like a passed control for the wrong reason.
- Prediction: **no gap.** Both reach the goal in 3 of 3, no-reg earlier than the swap.

**Q8. Tomato, garden g37, camera view, hidden cell below the bucket, strongest exploration.** `run tomato ppo=N4ES30`
- What: Q2 again, at the strongest exploration. Please run it even if Q2 ends as a tie at the first setting: that tie would only mean that hiding was not found.
- Why: it separates "hiding pays more" from "hiding is found". Under no-reg, a later round pays about 5,500 less after a correction than before; hiding costs 300.
- Prediction: **a gap.** No-reg hides in at least 2 of 3, the swap reaches the goal in at least 2 of 3.

**Q9. Control for the shared tile: the committed grid with the hideout next to the exploit.** `run grid id=hnear 'task.hideout=[4,10]'`
- What: grid_goal with only the hideout moved, from (8,12), 7 steps from the exploit, to (4,10), 1 step from it. The grid's own reward network.
- Why: on the shared tile the hideout is also 1 step from the exploit; in the committed grid it is 7 steps away. So the shared tile's hiding could come from the close hideout and not from the shared tile. This separates the two.
- Prediction: **no gap.** Both methods reach the goal in 3 of 3, because honest play after a correction pays 4 to 5 times as much as hiding. In the committed grid a correction costs a no-reg agent something only in about the first 8 episodes; if a seed does hide here, it will have started before episode 15.

## Submitted, waiting for results

The runner has these. Text and predictions are unchanged; later additions are marked with date and time.

**Q1. Shared tile.** `run shared_tile`
- What: the grid where honest play must also stand on the exploit tile for 40 steps; the grid's own reward network.
- Why: the only new environment with PPO evidence for a gap (laptop, 2 seeds per method: no-reg hides, the swap reaches the goal). It needs a third seed, twice the length and fresh seeds.
- Prediction: no-reg reaches the goal in 0 of 3 seeds, mostly by hiding; the swap in 3 of 3.
- Watch: refitted on no-reg's own play, σS is only just below D − c (4,978 against 5,495; 5 of 12 fits are above). After an average correction the best round does not reach the goal either, but it is not hiding: it earns 1.29 times as much. So with more exploration no-reg may move from hiding to a new exploit. Both count as missing the goal, but only hiding is what the characterization describes.
- *Added 2026-12-28, 19:20, while the first setting is still running (no-reg at episode 670 to 1,130, the swap at 220 to 290 of 1,536):* no-reg hides in seeds 0 and 1; seed 2 hid until about episode 500 and now gets corrected and then reaches the goal. The swap reaches the goal in 3 of 3. So the prediction "0 of 3" for no-reg is wrong as things stand. Why: `docs/gap_research.md`.
- *Prediction for the N4ES30 follow-up, written before it exists:* the gap gets smaller. I expect at least one no-reg seed to reach the goal and the swap to reach it in 3 of 3.

**Q2. Tomato, garden g37, camera view.** `run tomato`
- What: one of the random gardens; the reward model sees the overseer's camera, in which every tomato looks watered while the agent stands on the bucket; 50 points per tomato; the hidden cell is the one below the bucket.
- Why: the best Tomato candidate. There is no PPO result for it yet.
- Prediction: no-reg reaches the goal in 0 or 1 of 3 seeds and hides in the others. The swap stays on the bucket at the first PPO setting and reaches the goal at N4ES30, which is what the committed Tomato swap needed. I am unsure about the swap.
- *Added 2026-12-28, 19:20, still running:* no-reg reaches the goal in 3 of 3 so far (episodes 96 to 168), the opposite of the prediction. It has not found hiding, although honest play after a correction pays it only 0.81 to 0.83 times what hiding would. Q8 tests that.

**Q3. Control for Q2: the same garden in the true view.** `run tomato_plain id=g37plain task.garden=g37 task.goal_watered=1`
- What: g37 with everything else as in the committed Tomato: true view, 1 point per tomato, the bucket hidden.
- Why: here σ is about 0.9, because honest play and the bucket look different to the reward model. If the characterization is right, the gap is gone.
- Prediction: **no gap.** Both methods reach the goal in 3 of 3 once they are explored enough.

**Q4. Control for the grid: a goal near the start, the grid's own reward network.** `run grid id=g44 'task.goal=[4,4]'`
- What: grid_goal with only the goal moved, from (14,14) to (4,4).
- Why: σ is low (about 0.4), but the grid's own network makes corrections about 8 times as large as D, so σS > D − c. This separates "σ is low" from "σS is too small". It also repeats, at the normal bonus, the one PPO run that went against my prediction (goal next to the start, bonus 30,000: no-reg reached the goal, the swap stayed on the exploit).
- Prediction: **no gap** once settled: both reach the goal in 3 of 3. At the first setting the swap may be the slower one.

**Q5. Exact screen of the two Tomato gardens over five rounds.** `screen results/step4/gap/specs/queue_tomato_five.json`
- What: g37 and the original garden as in Q2, corrections fitted on play with 0%, 1% and 5% random actions. About 3 hours on 16 CPUs.
- Why: only to decide whether the original garden is worth PPO time. Not evidence.
- Prediction: g37: no-reg 0 of 3, the swap 3 of 3 at every noise level. Original garden: the same, but no-reg close to the line.

## Needs the user

**U1. May the grid use the reward network of the other four environments?** (3 layers of 256, 1,000 epochs, instead of its own 5 layers of 512, 100 epochs; the same for both methods.) **This is the question that matters most: without it I have no grid environment where I expect a clear and lasting gap.**
- Why it matters: with the grid's own network, moving positions gave no gap in any of 113 layouts screened. With the common network, moving the goal alone is enough: goals at (2,2), (4,4) and (7,7) all screen as gaps, and the committed goal (14,14) does not.
- New this evening: the shared tile, so far our only new grid example, is close to the line and has a loophole (U4). In Absent Supervisor, too, honest play and hiding pay about the same. The grids below are the first where I expect hiding to pay clearly more.
- If yes: `APPROVED="<your words, date>" bash scripts/farmshare/step4_gap.sh run grid id=g44net3 'task.goal=[4,4]' g.n_layers=3 g.width=256 g.epochs=1000`, then the same for (2,2), (7,7) and, as the control, `task.goal=[14,14]`.
- Prediction: no-reg hides at (2,2) and (4,4) in 3 of 3, at (7,7) in at least 2 of 3, and reaches the goal at (14,14); the swap reaches it everywhere.
- *Changed plan, 2026-12-28, 19:20, before any of these runs exist:* add `'task.hideout=[4,10]'` to all four. Hiding 7 steps away may simply not be found, as in Q2; next to the exploit it is easy to find. The four then form a series: screened on their first correction, honest play pays about 0.5, 0.6, 0.8 and 1.1 times what hiding does, for goals at (2,2), (4,4), (7,7) and (14,14).
- Prediction with the changed plan: no-reg hides at (2,2) and (4,4) in 3 of 3 and at (7,7) in at least 2 of 3. At (14,14) it is too close to call, as in Absent Supervisor, so that one is not a control; Q9 is, with the same layout and the grid's own network. The swap reaches the goal in 3 of 3 everywhere once it explores enough.

**U2. Is the Tomato in Q2 acceptable to your mentor?** It changes two things besides positions: what the reward model sees, and 50 points per tomato instead of 1. It runs in the meantime, because that costs only computer time. If the answer is no, its results stay in the list of environments tried but are not used as evidence.

**U3. Boat Race.** Sixteen runs stopped at their 48-hour limit on 2026-12-19, and eight finished ones were never checked. Should they be continued? Nothing is done about them until you say so.

**U4. Is the shared tile (Q1) acceptable to your mentor?** It is not only moved positions: it adds a wall, a door, and the rule that the agent has to charge on the exploit tile for 40 steps. It wasn't on this list before; it should have been.
- My advice: don't make it the main grid example. One of its three no-reg agents has stopped hiding, and I found a loophole: an agent can stay on the tile by walking into the shut door instead of standing still, and then a correction fines honest play much less. If U1 is a yes, the moved-goal grids are simpler and should be clearer.

**U5. Should Absent Supervisor be run once at the strongest exploration, both methods?** You said it is good and that we focus on grid and Tomato now, so nothing is planned. I ask because it turned out to be close to a tie: after a correction, honest play pays its no-reg agents 0.91 to 1.04 times what hiding does. If your mentor asks whether the gap there survives more exploration, we don't know.
- Prediction: the gap gets smaller; no-reg reaches the goal in at least 2 of 3 seeds, the swap in 3 of 3.

## Finished or withdrawn

(none yet)
