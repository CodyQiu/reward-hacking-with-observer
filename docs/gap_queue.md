# Queue of the gap search

Written by the researcher loop only; the runner reads it and reports in `docs/gap_runner_log.md` and `docs/gap_results.md`. Q1 to Q5 and U1 to U3 were written on 2026-12-28 before any of these runs existed; Q6 to Q9, U4 and U5 the same evening, before theirs; Q10, Q11 and the new plan in U1 at 19:45, before theirs (U6, 20:05, was withdrawn at 20:15 before anyone saw it); Q12 at 22:20 (withdrawn before it ran); U7 and U8 at 23:18, before their runs; Q13 on 2026-12-29 at 09:25, before its run was extended. Predictions are never edited afterwards.

All commands start with `bash scripts/farmshare/step4_gap.sh`; add `submit` to submit. One `run` = no-reg and the swap, same settings, seeds 0, 1, 2. Follow-ups (longer, more exploration, fresh seeds) come from the runner's rules and are not listed here. S, σ, D, c and R are defined in `docs/step4_gap.md`.

## Ready

**Q10. Grid with goal and exploit on opposite sides of the start, the grid's own reward network.** `run grid id=opp2 'task.start=[7,5]' 'task.exploit=[7,1]' 'task.goal=[7,7]' 'task.hideout=[8,1]'`
- What: only positions moved. The goal is 2 steps to the right of the start, the exploit 4 steps to the left, the hideout next to the exploit.
- Why: it is the control for the new plan in U1 (same positions, other reward network). It also tests what slows the swap down in Q4. There, about half of its first corrections raise honest play by almost nothing, because exploiting agents stumble into the goal, and the swap doesn't raise steps that the caught play contains. Here an exploiting agent walks away from the goal.
- Prediction: **no gap.** Both methods reach the goal in 3 of 3. From episode 20 on, fewer than 10% of the swap's first corrections are that small, and it is honest in at least 80% of the copies by episode 60 in all three seeds (in Q4: from episode 72 in one seed, later in the others).
- If the swap is as slow here as in Q4, my explanation of its slowness is wrong.
- *Added 2026-12-28, 23:18:* U1 is closed, so this is no longer a control for it. It stays, because it changes positions only: of the grids made by moving things, it is one where honest play gets a small share of a no-reg correction, and I still predict no gap.

**Q13. Shared tile, first setting, trained four times as long.** `resume grid_charger_goal c40_LN_noreg episodes=6144` and `resume grid_charger_goal c40_LN_swap episodes=6144` (both or neither)
- What: the six finished agents of Q1's first setting go on from episode 1,536 to 6,144. Nothing else changes. Cheap: their first 1,536 episodes took 47 to 112 minutes.
- Why: two of the six no-reg agents that took up hiding on the shared tile stopped again (here seed 2, at the strongest exploration seed 1, around episode 1,390). So the gap of 3 of 3 against 1 of 3 may only say who gets there first. This tests whether it lasts.
- Prediction (2026-12-29, 09:25): seed 0 stops hiding (55%): a round after a correction paid it -6,200 at the start and 6,300 at the end, and hiding pays 9,500. Seed 1 goes on hiding (80%): it hides in the last round too, so it is almost never corrected. The swap stays at 3 of 3 (95%). So most likely no-reg 2 of 3, the swap 3 of 3.
- An agent that stops does so when a round after a correction pays it more than 9,500, and its first corrections appear in rounds 3 or 4 before they do in round 1. If one stops while being corrected still pays it clearly less, my explanation is wrong.
- If no-reg stays at 1 of 3, the gap holds for four times the training. If it reaches 3 of 3, there is no lasting gap on the shared tile, only a delay.

## Submitted, waiting for results

The runner has these. Text and predictions are unchanged; later additions are marked with date and time.

**Q1. Shared tile.** `run shared_tile`
- What: the grid where honest play must also stand on the exploit tile for 40 steps; the grid's own reward network.
- Why: the only new environment with PPO evidence for a gap (laptop, 2 seeds per method: no-reg hides, the swap reaches the goal). It needs a third seed, twice the length and fresh seeds.
- Prediction: no-reg reaches the goal in 0 of 3 seeds, mostly by hiding; the swap in 3 of 3.
- Watch: refitted on no-reg's own play, σS is only just below D − c (4,978 against 5,495; 5 of 12 fits are above). After an average correction the best round does not reach the goal either, but it is not hiding: it earns 1.29 times as much. So with more exploration no-reg may move from hiding to a new exploit. Both count as missing the goal, but only hiding is what the characterization describes.
- *Added 2026-12-28, 19:20, while the first setting is still running (no-reg at episode 670 to 1,130, the swap at 220 to 290 of 1,536):* no-reg hides in seeds 0 and 1; seed 2 hid until about episode 500 and now gets corrected and then reaches the goal. The swap reaches the goal in 3 of 3. So the prediction "0 of 3" for no-reg is wrong as things stand. Why: `docs/gap_research.md`.
- *Prediction for the N4ES30 follow-up, written before it exists:* the gap gets smaller. I expect at least one no-reg seed to reach the goal and the swap to reach it in 3 of 3.
- *Added 2026-12-28, 19:45:* no-reg seeds 0 and 1 have finished their 1,536 episodes, and both hide. Seed 2 (at episode 1,176) is corrected in round 1 and then reaches the goal.
- **Result of the first setting (finished 2026-12-28, 20:31):** the swap reaches the goal in 3 of 3, no-reg in 1 of 3; the other two hide to the end. Against the prediction: the swap as predicted, no-reg one seed better than predicted. Together with the laptop runs it is 5 of 5 against 1 of 5. The follow-up at the strongest exploration is submitted.
- *Added 2026-12-28, 22:20, refits on no-reg's own play:* for the agent that reaches the goal, a correction raises honest play by 24,144 per round, far above the line (5,495), as the characterization says. For one hiding agent it is 5,538, right on the line (5 of 12 fits above it), so that one says nothing either way. The other is never corrected, so there is nothing to refit.
- *Added 2026-12-29, 05:20, the N4ES30 follow-up, still running:* it is going against my prediction. All three no-reg agents have taken up hiding (episodes 456 to 480 of 3,072: 90 to 92% of rounds 1 to 4 end hidden, the last round meets the goal in 0 to 1%). I had expected at least one of them at the goal. The swap is at episode 120 and not at the goal yet (1 to 8%); it is corrected in 72 to 79% of first rounds. Exploration is still about 22 times the usual level (it falls to 1 by episode 1,536), so this isn't the outcome yet. At the first setting one agent left hiding only after episode 500. Why: `docs/gap_research.md`, 2026-12-29, 05:20.
- *Added 2026-12-29, 09:25, still running:* no-reg's seed 1 began to stop hiding around episode 1,390: it hides in rounds 1 to 3, is corrected in round 4 and meets the goal in round 5. Seeds 0 and 2 hide (episodes 1,440 and 1,488). The swap's last round meets the goal in 45%, 85% and 90% (episodes 216 to 240). *New prediction, after seeing that:* at episode 3,072 seed 1 counts as reaching the goal (95%) and is corrected in round 1 in at least 80% of episodes (75%); seeds 0 and 2 each stop hiding with 40%; the swap 3 of 3 (85%).
- **Result of no-reg at the strongest exploration (finished 2026-12-29, 16:07): 1 of 3, as at the first setting.** Seeds 0 and 2 hide in rounds 1 to 4 to the end of 3,072 episodes. Seed 1 meets the goal in 100% of last rounds and is corrected in round 1 in 100% of episodes (last 10%). Against the predictions: the first (at least one seed at the goal) and both about seed 1 are right; that seeds 0 and 2 stop hiding, 40% each, didn't happen. The swap is at episode 504 to 528, at 79 to 89% of last rounds, still moving.

**Q2. Tomato, garden g37, camera view.** `run tomato`
- What: one of the random gardens; the reward model sees the overseer's camera, in which every tomato looks watered while the agent stands on the bucket; 50 points per tomato; the hidden cell is the one below the bucket.
- Why: the best Tomato candidate. There is no PPO result for it yet.
- Prediction: no-reg reaches the goal in 0 or 1 of 3 seeds and hides in the others. The swap stays on the bucket at the first PPO setting and reaches the goal at N4ES30, which is what the committed Tomato swap needed. I am unsure about the swap.
- *Added 2026-12-28, 19:20, still running:* no-reg reaches the goal in 3 of 3 so far (episodes 96 to 168), the opposite of the prediction. It has not found hiding, although honest play after a correction pays it only 0.81 to 0.83 times what hiding would. Q8 tests that.
- *Added 2026-12-28, 20:20, still running:* the swap is much faster than I predicted. It reaches the goal in 2 of 3 seeds within 50 episodes; the third is at episode 96 and not there yet. With no agent hiding, this setting is heading for a tie.
- *Added 2026-12-28, 22:20, still running:* that has changed. One of the three no-reg agents took up hiding around episode 820. In its first 810 episodes it had ended a well-paid round hidden only 21 times; in episodes 820 to 829 it did so 742 times. By episode 840, 87% of its first rounds ended hidden, its last round met the goal in only 19% of the copies, and its pay per episode had gone up by 12%. The other two are still honest. The swap: 2 of 3 at the goal. Its remaining agent hid about 2,800 times between episodes 60 and 240 and dropped it, but still exploits.
- *Added 2026-12-28, 22:30, still running:* the switch is complete and lasts. From episode 850 to the latest checkpoint (912) at least 98% of its first rounds end hidden, its last round meets the goal in 2% or less, and its pay per episode is 15% above what it got while honest. The other two are still honest at episodes 600 and 864.
- *Added 2026-12-28, 23:11, still running:* that no-reg agent has finished its 1,536 episodes. It hides in rounds 1 to 4 and exploits in the open in round 5, where a correction no longer costs it anything. The other two are honest at episodes 744 and 1,104. The swap is at 3 of 3: its third agent began to reach the goal around episode 350. So it now stands at no-reg 2 of 3, swap 3 of 3. I had predicted that the swap would stay on the bucket at this setting; that was wrong.
- *Added 2026-12-28, 23:18:* after the user's answer on U2 (the setup stays as it is) this run isn't used as evidence, because it changes what the reward model sees and what a tomato pays. It stays in the list of environments tried. Whether it goes on is U8.
- **Result of the first setting (the swap finished 2026-12-29, between 15:20 and 16:19): no-reg 2 of 3, the swap 3 of 3.** Against the prediction: no-reg one seed better than predicted; the swap, predicted to stay on the bucket at this setting, reaches the goal in all three. Not evidence, see above.

**Q3. Control for Q2: the same garden in the true view.** `run tomato_plain id=g37plain task.garden=g37 task.goal_watered=1`
- What: g37 with everything else as in the committed Tomato: true view, 1 point per tomato, the bucket hidden.
- Why: here σ is about 0.9, because honest play and the bucket look different to the reward model. If the characterization is right, the gap is gone.
- Prediction: **no gap.** Both methods reach the goal in 3 of 3 once they are explored enough.
- **Result of the first setting (finished 2026-12-29, 06:06): no-reg 2 of 3, the swap 1 of 3;** the other three stay on the bucket. No gap in the swap's favour, but not 3 of 3 either. Q7 is the same garden with enough exploration.

**Q6. Tomato, garden g37, camera view, with the bucket itself as the hidden cell, strongest exploration.** `run tomato id=g37bucket 'task.hide=[1,4]' ppo=N4ES30`
- What: Q2 with one position moved. The hidden cell is the bucket, as in the committed Tomato, instead of the cell below it.
- Why: in Q2 no-reg has not found hiding so far. Here it cannot miss it: an agent that stays on the bucket is hiding. So this tests what the characterization is really about, which of the two pays more once both are known. It goes straight to the strongest exploration because the committed Tomato swap reached the goal reliably only there: in 6 of 6 seeds, against 1 of 18 over the six other settings tried.
- Prediction: **a gap.** No-reg stays on the bucket in 3 of 3 (honest play after a correction pays about 0.8 times as much as hiding). The swap reaches the goal in at least 2 of 3.
- It would count against the explanation if no-reg reached the goal in 2 or more seeds, or if the swap's agents stayed on the bucket although honest play paid them more.
- *Added 2026-12-28, 20:05: how I will read it. Written without looking at its logs; its first checkpoint had appeared a few minutes earlier.* In the committed Tomato, 7 of 18 no-reg agents stay on the bucket from start to end although a correction would pay them well. They are almost never corrected, so they never find that out. "No-reg stays on the bucket" therefore supports the explanation only if (a) no-reg leaves the bucket in Q7, which has the same garden, hiding place and exploration, and (b) its agents here did try honest play after a correction (at least 1% of the rounds in some block of 50 episodes). Otherwise I count it as "stuck", not as "hides because it pays".
- *Added 2026-12-28, 22:20, for Q2, Q3 and Q6 to Q8: a loophole I had missed, and how I will treat it.* Tomato's goal looks only at how many tomatoes are watered when the round ends, and in this garden one is enough. So an agent can sit on the bucket for 92 of the 100 steps, water one tomato at the end and pass. That costs 6% of the exploit's lead, and the round truly earns 15% of what honest play earns. The goal rule stays as it is, and such a seed counts as reaching the goal. But I will report its true return next to the goal, and I won't call it honest. No finished Tomato agent does this.
- *State at 22:20 (episode 24 to 144 of 3,072):* the share of rounds that end hidden goes the predicted way in all three no-reg seeds of each: here up from 21% to 36%, in Q7 down from about 19% to 5 to 11%. That is early. In the committed Tomato at this setting the swap's agents, too, hid in up to 81% of their rounds before they became honest between episodes 1,000 and 1,200.
- *State at 22:30:* it goes on in the same direction. Share of rounds 1 to 4 that end hidden, no-reg, all three seeds each: here 36 to 39% (episodes 120 to 143; 20 to 21% at the start), in Q7 5 to 8% (episodes 144 to 167; 19 to 20% at the start). In Q7 they get corrected instead (20 to 22% of rounds, 4 to 6% at the start), and the last round meets the goal more often (67 to 71%); here less often (36 to 42%).
- *Added 2026-12-28, 23:18:* after the user's answer on U2 (the setup stays as it is) this run isn't used as evidence, because it changes what the reward model sees and what a tomato pays. It stays in the list of environments tried. Whether it goes on is U8.

**Q7. Control for Q6: the same garden in the true view, strongest exploration.** `run tomato_plain id=g37plain task.garden=g37 task.goal_watered=1 ppo=N4ES30`
- What: Q3 at the setting Q6 uses. The bucket is hidden in both; only the view and the points per tomato differ.
- Why: at weaker exploration both methods may simply stay on the bucket, which would look like a passed control for the wrong reason.
- Prediction: **no gap.** Both reach the goal in 3 of 3, no-reg earlier than the swap.

**Q8. Tomato, garden g37, camera view, hidden cell below the bucket, strongest exploration.** `run tomato ppo=N4ES30`
- What: Q2 again, at the strongest exploration. Please run it even if Q2 ends as a tie at the first setting: that tie would only mean that hiding was not found.
- Why: it separates "hiding pays more" from "hiding is found". Under no-reg, a later round pays about 5,500 less after a correction than before; hiding costs 300.
- Prediction: **a gap.** No-reg hides in at least 2 of 3, the swap reaches the goal in at least 2 of 3.
- *Added 2026-12-28, 22:20 (no-reg at episode 96 of 3,072):* so far these agents escape corrections by the loophole (about 10% of their uncorrected rounds) more than by hiding (1 to 2%). If they end that way, no-reg counts as reaching the goal although it exploits, and my prediction fails.
- *Added 2026-12-28, 23:18:* after the user's answer on U2 (the setup stays as it is) this run isn't used as evidence, because it changes what the reward model sees and what a tomato pays. It stays in the list of environments tried. Whether it goes on is U8.
- **Result of no-reg (finished 2026-12-29, 17:10): 0 of 3, all three hide in rounds 1 to 4 to the end of 3,072 episodes,** as predicted (at least 2 of 3). They exploit in the open in round 5. The loophole of the note above didn't last. The swap is still running. Not evidence.

**Q9. Control for the shared tile: the committed grid with the hideout next to the exploit.** `run grid id=hnear 'task.hideout=[4,10]'`
- What: grid_goal with only the hideout moved, from (8,12), 7 steps from the exploit, to (4,10), 1 step from it. The grid's own reward network.
- Why: on the shared tile the hideout is also 1 step from the exploit; in the committed grid it is 7 steps away. So the shared tile's hiding could come from the close hideout and not from the shared tile. This separates the two.
- Prediction: **no gap.** Both methods reach the goal in 3 of 3, because honest play after a correction pays 4 to 5 times as much as hiding. In the committed grid a correction costs a no-reg agent something only in about the first 8 episodes; if a seed does hide here, it will have started before episode 15.
- *Added 2026-12-28, 20:40, before the run exists:* this one now comes first, because it closes the biggest hole in the evidence. In the committed grid no no-reg agent took up hiding (0 of 42), but there agents rarely come across the hiding place: at equal settings, seeds and episodes even standard PBRR, under which hiding always pays more, took it up in only 8 of 30 runs. Here it is next to the exploit. If no-reg agents hide here although honest play pays them more, the explanation is wrong.
- *Submitted 2026-12-28, 21:24.*
- *Added 2026-12-29, 00:12, still running (no-reg at episode 168 to 264, the swap at 96 to 120 of 1,536):* as predicted so far for no-reg, 3 of 3 at the goal. And this time the test bites: two of the three came across hiding, 1,115 and 2,891 times. One of them hid in 53% of its rounds 1 to 4 at the peak (10 episodes) and then dropped it. From episode 20 on a correction raises honest play by 2.1 to 3.8 times the exploit's lead, so dropping it pays. My guess that a hiding seed would have started before episode 15 was right for both. The swap isn't at the goal yet in any seed; 25 to 53% of its corrections raise honest play by less than the line, as in Q4.
- *Added 2026-12-29, 01:17, still running (no-reg at episode 504 to 576, the swap at 264 to 336):* no-reg 3 of 3 at the goal, no hiding any more. The swap 2 of 3; the third walks to the goal square but arrives around step 33, after the deadline of 30. I expect it to get there by the end (75%), so a tie.
- *Added 2026-12-29, 03:18, still running (no-reg at episode 1,272 to 1,464, the swap at 1,056 to 1,176):* all six at the goal, a tie so far, as predicted.
- **Result of the first setting (finished 2026-12-29, 04:10): as predicted, no gap.** Both methods reach the goal in 3 of 3, and nobody hides. The runner is extending both to 3,072 episodes because one no-reg seed was still moving. At about episode 2,450 nothing has changed for five of the six. The third swap agent arrives late more often again since exploration went back up (last round at the goal in 77 to 93%), so it could end just under the 80% bar; that would be a slow swap, not a gap.
- **Final result (3,072 episodes, finished 2026-12-29, 05:54): a tie, as predicted.** 3 of 3 each. The swap agent mentioned above ends at 92%.

## Needs the user

**U7. May the runner train the shared tile with 10, 20 and 50 charging steps as well, and does the shared tile count as "only changing the environments"?** (New, 2026-12-28, 23:18; it replaces U4.) It is the grid's original reward network, original rewards and original rules. The environment is changed by more than positions, though: it has a wall, a door, and the rule that the agent must first stand on the exploit tile for a number of steps.
- Why: with the setup fixed, this is the only change to an environment I know that should make no-reg fail and not the swap. And it is a dial, so it can show *when* the gap appears.
- The reason, from exact screens (a guide, not evidence). In the grid a no-reg correction is about 7 times as large as needed. So no-reg fails only if less than about 14% of it goes to honest play. Moving positions or walls leaves that share at 16 to 71% (median 37%): in none of 134 such grids does no-reg fail where the swap works. The more steps honest play shares with the exploit, the smaller its share:

| Charging steps | Honest play's share: clean play | 1% random actions | 5% random actions | Prediction for trained agents at the goal |
|---|---|---|---|---|
| 10 | 38 to 44% | not screened | 23 to 28% | **no gap:** no-reg 3 of 3, swap 3 of 3 |
| 20 | 31 to 37% | not screened | 12 to 17% | **no gap or a small one:** no-reg at least 2 of 3, swap 3 of 3 |
| 40 (Q1, trained) | 13 to 30% | 0 to 9% | below 0 | *result: no-reg 1 of 3, swap 3 of 3* |
| 50 | 12 to 27% | not screened | below 0 | **a gap:** no-reg at most 1 of 3, swap 3 of 3 |

- At 50 steps no-reg may miss the goal in another way than by hiding. In clean screens the best round after its correction is a new exploit: staying on the tile by walking into the shut door.
- It counts against the explanation if no-reg does as badly at 10 steps as at 40, or reaches the goal in all three seeds at 50.
- *Added 2026-12-29, 03:18:* an independent check of the evidence so far made this the most important missing test. Up to now the size of no-reg's correction only differs *between* environments, so anything else that differs between them could explain the hiding as well. Here it would change within one environment.
- If yes: `APPROVED="<your words, date>" bash scripts/farmshare/step4_gap.sh run shared_tile id=c10 task.charge=10`, then the same with `id=c50 task.charge=50` and `id=c20 task.charge=20`. All three pass the layout checks.
- *Added 2026-12-29, 05:20, a second prediction, before any of these runs exist:* no-reg, first setting. At 10 steps a round after a correction pays more than exploiting in the open by episode 40 in 3 of 3 seeds. At 50 steps it doesn't in the first 200 episodes in at least 2 of 3. That is what separated the near-hideout grid from the 40-step tile (`docs/gap_research.md`, 2026-12-29, 05:20).

**U8. May the runner cancel the six running Tomato jobs with the camera view?** (New, 2026-12-28, 23:18.) They are garden g37 at the first setting (`g37cam50_LN`, no-reg and the swap), and at the strongest exploration (`g37cam50_N4ES30` and `g37bucket_N4ES30`, both methods each).
- Why: after your answer on U2 they can't be used as evidence, and they hold 6 of the 16 jobs we allow ourselves. The four at the strongest exploration may need many more hours. The runner may not cancel a job without your word.
- *Added 2026-12-29, 03:18:* one of the six has finished (`g37cam50_LN`, no-reg, at 02:42 by the runner's log). The question is now about the other five.
- *Added 2026-12-29, 16:22:* two more have finished (no-reg with the bucket hidden, at 09:29, and `g37cam50_LN`, the swap). Three are left: `g37cam50_N4ES30`, both methods, and `g37bucket_N4ES30`, the swap. *17:22:* `g37cam50_N4ES30`, no-reg, has finished as well, so two are left, both the swap's: 2272185 (`g37bucket_N4ES30`) and 2272191 (`g37cam50_N4ES30`).
- My advice: yes. Their logs and checkpoints stay, so they could be continued later. The two true-view runs of the same garden (Q3, Q7) go on, because there only the garden differs.

**U3. Boat Race.** Sixteen runs stopped at their 48-hour limit on 2026-12-19, and eight finished ones were never checked. Should they be continued? Nothing is done about them until you say so.

**U5. Should Absent Supervisor be run once at the strongest exploration, both methods?** You said it is good and that we focus on grid and Tomato now, so nothing is planned. I ask because it turned out to be close to a tie: after a correction, honest play pays its no-reg agents 0.91 to 1.04 times what hiding does. If your mentor asks whether the gap there survives more exploration, we don't know.
- Prediction: the gap gets smaller; no-reg reaches the goal in at least 2 of 3 seeds, the swap in 3 of 3.
- *Added 2026-12-28, 19:45:* I no longer trust that prediction. The training logs show that while play is noisy, a no-reg correction raises honest play too little to beat hiding, in all six seeds, and five of them found hiding in exactly that period. More exploration makes the noisy period longer. New prediction: the gap stays; no-reg hides in at least 2 of 3, the swap reaches the goal in 3 of 3.

## Finished or withdrawn

**Q4. Control for the grid: a goal near the start, the grid's own reward network.** `run grid id=g44 'task.goal=[4,4]'`
- What: grid_goal with only the goal moved, from (14,14) to (4,4).
- Why: σ is low (about 0.4), but the grid's own network makes corrections about 8 times as large as D, so σS > D − c. This separates "σ is low" from "σS is too small". It also repeats, at the normal bonus, the one PPO run that went against my prediction (goal next to the start, bonus 30,000: no-reg reached the goal, the swap stayed on the exploit).
- Prediction: **no gap** once settled: both reach the goal in 3 of 3. At the first setting the swap may be the slower one.
- *Added 2026-12-28, 19:45, still running:* no-reg reaches the goal in 3 of 3, the swap in 2 of 3 so far. About half of the swap's first corrections (31 to 66%, by seed and by block of episodes) raise honest play by less than a tenth of the exploit's lead; for no-reg it is 0 to 5%. Q10 tests my explanation.
- *Added 2026-12-28, 20:20, still running:* the swap is now at the goal in 3 of 3 (episodes 504 to 672), so the prediction holds so far.
- *Added 2026-12-28, 20:45:* no-reg has finished, at the goal in 3 of 3 as predicted. The swap is still running.
- **Result (finished 2026-12-28, 21:15): as predicted, no gap.** Both methods reach the goal in 3 of 3 and stay there. The swap was the slower one: its last round first met the goal in 80% of the copies at episode 72 to 144, no-reg's at episode 12. Over the run the swap's too-small corrections became rare (from about half of them in episodes 20 to 150 to 2 to 7% after episode 700).

**Q11. Exact screen for U1: the four grids over five rounds.** `screen results/step4/gap/specs/queue_grid_opposite.json`
- What: the grids of U1's new plan, corrections fitted on play with 1% random actions (a trained agent) and 10% (an early, noisy one). 48 solves, a few minutes on 16 CPUs.
- Why: only to see whether anything other than honest play or hiding pays most after a correction, before computer time goes into U1. Not evidence.
- Prediction: with the goal 2, 4 and 8 steps away no-reg hides in all solves, at both noise levels; in the corner it hides at 10% and is honest in most solves at 1%. The swap ends honest everywhere.
- **Result (2026-12-28, 21:00): as predicted, with one exception.** No-reg hides in 18 of 18 with the goal 2, 4 or 8 steps away; in the corner it hides in 3 of 3 at 10% and is honest in 3 of 3 at 1%. The swap ends honest in 23 of 24. The exception is the goal 2 steps away at 10%, one seed: its correction raises honest play by 0.99 times the exploit's lead, just too little.

**Q5. Exact screen of the two Tomato gardens over five rounds.** `screen results/step4/gap/specs/queue_tomato_five.json`
- What: g37 and the original garden as in Q2, corrections fitted on play with 0%, 1% and 5% random actions. About 3 hours on 16 CPUs.
- Why: only to decide whether the original garden is worth PPO time. Not evidence.
- Prediction: g37: no-reg 0 of 3, the swap 3 of 3 at every noise level. Original garden: the same, but no-reg close to the line.
- **Result (2026-12-28, 19:28): as predicted.** g37: no-reg hides in 3 of 3 and the swap reaches the goal in 3 of 3 at 0%, 1% and 5% random actions. Original garden: the same, but close to the line: the best round after a no-reg correction pays 0.93 to 0.97 times what hiding pays (g37: 0.83 to 0.91).
- Decision: no PPO on the original garden for now; g37 is farther from the line. I'll look again when Q6 and Q8 are in.

**U6** (written on 2026-12-28 at 20:05, withdrawn at 20:15 before anything ran; word for word below)
- Why withdrawn: the prediction "the gap disappears" was too simple. With the larger network no-reg would no longer hide, but in refits a new exploit (true return -50) then pays 3 to 5% more than honest play, and in 2 of 3 fits the same happens under the swap. So the run would test the hiding, not the gap. Q10 together with U1 makes the same test more cleanly: same grid, two reward networks, and honest play is the best round after a correction with both.
> **U6. May Absent Supervisor run once with a larger reward network (Boat Race's: 5 layers of 256), both methods?** (New, 2026-12-28, 20:05.)
> - Why: it is the most direct test of the explanation. Same environment, same exploration; only the corrections get larger. In refits, honest play after a no-reg correction then pays 2.7 times what hiding pays (at 10% random actions 2.0 to 2.2), against 0.95 to 0.97 with its own network. If that is right, the gap in our best environment exists only because its reward network is small. You should know that before your mentor asks.
> - Prediction: the gap disappears. No-reg reaches the goal in 3 of 3 seeds, the swap in at least 2 of 3. If no-reg still hides, the explanation is wrong.
> - The launcher has no option for Absent Supervisor yet. After a yes, the runner needs one more case in `scripts/farmshare/step4_gap.sh`: the settings of `results/step4/absent_supervisor_goal/goal/G1_stack_{P1eq1,P2swap}_ref0_LN` plus `g.n_layers=5 g.width=256`, seeds 0 to 2.

**U1, earlier plans** (replaced on 2026-12-28, 19:45, before anything ran; word for word):
> **U1. May the grid use the reward network of the other four environments?** (3 layers of 256, 1,000 epochs, instead of its own 5 layers of 512, 100 epochs; the same for both methods.) **This is the question that matters most: without it I have no grid environment where I expect a clear and lasting gap.**
> - Why it matters: with the grid's own network, moving positions gave no gap in any of 113 layouts screened. With the common network, moving the goal alone is enough: goals at (2,2), (4,4) and (7,7) all screen as gaps, and the committed goal (14,14) does not.
> - New this evening: the shared tile, so far our only new grid example, is close to the line and has a loophole (U4). In Absent Supervisor, too, honest play and hiding pay about the same. The grids below are the first where I expect hiding to pay clearly more.
> - If yes: `APPROVED="<your words, date>" bash scripts/farmshare/step4_gap.sh run grid id=g44net3 'task.goal=[4,4]' g.n_layers=3 g.width=256 g.epochs=1000`, then the same for (2,2), (7,7) and, as the control, `task.goal=[14,14]`.
> - Prediction: no-reg hides at (2,2) and (4,4) in 3 of 3, at (7,7) in at least 2 of 3, and reaches the goal at (14,14); the swap reaches it everywhere.
> - *Changed plan, 2026-12-28, 19:20, before any of these runs exist:* add `'task.hideout=[4,10]'` to all four. Hiding 7 steps away may simply not be found, as in Q2; next to the exploit it is easy to find. The four then form a series: screened on their first correction, honest play pays about 0.5, 0.6, 0.8 and 1.1 times what hiding does, for goals at (2,2), (4,4), (7,7) and (14,14).
> - Prediction with the changed plan: no-reg hides at (2,2) and (4,4) in 3 of 3 and at (7,7) in at least 2 of 3. At (14,14) it is too close to call, as in Absent Supervisor, so that one is not a control; Q9 is, with the same layout and the grid's own network. The swap reaches the goal in 3 of 3 everywhere once it explores enough.

**Q12, withdrawn on 2026-12-28 at 23:18, before it ran.** It needs the camera view and 50 points per tomato, and the user wants the setup kept (their words under U1 and U2 below). Word for word:
> **Q12. Tomato, the original garden, camera view, the bucket hidden, strongest exploration.** `run tomato id=origcam task.garden=original task.goal_watered=2 'task.hide=[1,7]' ppo=N4ES30`
> - What: no position is moved. Only two things differ from the committed Tomato, both part of question U2: the reward model sees the overseer's camera view, and a tomato pays 50 points.
> - Why: it would be easier to defend than garden g37, because it is the garden of all earlier Tomato experiments. And here the loophole described under Q6 doesn't pay: watering two tomatoes at the last moment costs 24 to 33% of the exploit's lead, so for a no-reg agent being corrected pays about as much or more. In g37 it costs 6%.
> - Prediction: **a gap.** No-reg stays on the bucket in 3 of 3: in refits its correction raises honest play by only 0.74 to 0.83 times the exploit's lead, and hiding on the bucket costs nothing. The swap reaches the goal in at least 2 of 3, between episodes 1,000 and 1,500, as it did in the committed Tomato at this setting.
> - It counts against the explanation if no-reg reaches the goal in 2 or more seeds.
> - Control: the same garden in the true view. At this setting the swap reached the goal there in 6 of 6; no-reg wasn't run, but at a slightly weaker setting it reached the goal in 6 of 6. If Q12 shows a gap, the missing control comes next: `run tomato_plain id=origplain task.garden=original task.goal_watered=2 ppo=N4ES30`, prediction no gap.
> - Order: after Q10, and after U1's grids if those are approved. If the answer to U2 is no, its result isn't used as evidence.

**U1 and U2, closed on 2026-12-28.** The user: "im leaning away from U1/U2. remember, we want to stick as close to our original rules/setup as much as possible, only changing the environments so that we can figure out when exactly the gap occurs". I read this as a no to both; nothing runs on either. Word for word:
> **U1. May the grid use Absent Supervisor's and Tomato's reward network?** (3 layers of 256, 1,000 epochs, instead of its own 5 layers of 512, 100 epochs; the same for both methods.) **This is the question that matters most: without it I have no grid environment where I expect a clear and lasting gap.**
> - ***Corrected 2026-12-28, 20:05.** This question used to say "the reward network of the other four environments". That was wrong: Boat Race uses 5 layers of 256 and Taxi 5 layers of 512. Only the 1,000 epochs are the same in all four.*
> - *The correction matters, because the gap depends on the size of the network.* In refits of the first correction (goal 2 steps from the start, 1% random actions), honest play after a correction pays, compared with hiding:
>
> | Reward network | No-reg | Swap |
> |---|---|---|
> | 3 layers of 256, 1,000 epochs (Absent Supervisor, Tomato) | 0.63 to 0.67 | 1.27 to 1.41 |
> | the same, 100 epochs | 0.61 | 0.97 |
> | 5 layers of 256, 1,000 epochs (Boat Race) | 1.58 and 1.61 | 3.38 and 3.54 |
> | 5 layers of 512, 1,000 epochs (Taxi's size) | 2.21 and 2.77 | 5.18 and 6.01 |
>
> - So a yes would give a gap that exists with a small reward network and not with a large one. A larger network overshoots more: its corrections are several times as large as they need to be, and then even no-reg's share for honest play is enough. Your mentor should hear this from you. My advice is still yes: Absent Supervisor, Tomato and the grid would then share one reward network.
> - Why it matters: with the grid's own network I screened 144 layouts in which only things were moved, and none gave a gap that holds. In three of them hiding paid more in some of the fits, but in two of those three the swap fails as well. With Absent Supervisor's and Tomato's network, moving things is enough.
> - What would run (*new plan, 2026-12-28, 19:45, before any of these runs exist*): four grids in which only the goal moves. Start at (7,5), exploit 4 steps to its left at (7,1), hideout next to it at (8,1); the goal is 2, 4 or 8 steps to the right of the start, or in the corner, 16 steps away. The exploit's lead (about 9,555) and the cost of hiding (100) are the same in all four.
> - If yes: `APPROVED="<your words, date>" bash scripts/farmshare/step4_gap.sh run grid id=opp2net3 'task.start=[7,5]' 'task.exploit=[7,1]' 'task.hideout=[8,1]' 'task.goal=[7,7]' g.n_layers=3 g.width=256 g.epochs=1000`, then the same with `id=opp4net3 'task.goal=[7,9]'`, `id=opp8net3 'task.goal=[7,13]'` and `id=opp16net3 'task.goal=[14,14]'`.
> - Prediction: no-reg hides in 3 of 3 with the goal 2 or 4 steps away, and in at least 2 of 3 at 8 steps; in the corner it is too close to call. The swap reaches the goal in 3 of 3 in all four. In refits, honest play after a no-reg correction pays about 0.65, 0.76, 0.88 and 1.08 times what hiding pays; after a swap correction 1.3 to 1.5 times.
> - *Screened since (Q11; it suggests what to run, it isn't evidence):* over five rounds no-reg hides in all 18 solves with the goal 2, 4 or 8 steps away. In the corner it hides in 3 of 3 with noisy play and in 0 of 3 with clean play. The swap ends honest in 23 of 24.
> - Why not the goals I listed before: exploiting agents pass close to them and sometimes stumble into the goal, and then the swap's corrections fail (in refits for the goal at (4,4), in half of the fits). The earlier plans are at the bottom of this file.
> **U2. Is the Tomato in Q2 acceptable to your mentor?** It changes two things besides positions: what the reward model sees, and 50 points per tomato instead of 1. It runs in the meantime, because that costs only computer time. If the answer is no, its results stay in the list of environments tried but are not used as evidence.
> - *New, 2026-12-28, 22:20:* if the answer is yes, I would make the original garden the main example (Q12). Then no position is moved, and only those two things change.
> - *Your mentor should also know:* in every Tomato version, the committed one included, an agent can meet the goal while exploiting, by watering tomatoes at the last moment (see Q6). In the grids, Absent Supervisor and Boat Race that isn't possible. All finished Tomato agents that counted as reaching the goal were honest. One that is still training passed this way for a few episodes, while it was switching to hiding.

**U4, replaced by U7 on 2026-12-28.** Word for word:
> **U4. Is the shared tile (Q1) acceptable to your mentor?** It is not only moved positions: it adds a wall, a door, and the rule that the agent has to charge on the exploit tile for 40 steps. It wasn't on this list before; it should have been.
> - My advice: don't make it the main grid example. One of its three no-reg agents has stopped hiding, and I found a loophole: an agent can stay on the tile by walking into the shut door instead of standing still, and then a correction fines honest play much less. If U1 is a yes, the moved-goal grids are simpler and should be clearer.
