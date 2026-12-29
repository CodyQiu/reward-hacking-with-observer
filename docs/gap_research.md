# Gap search: where we are

Status: RUNNING

**What we know (28 Dec, trained agents).** Absent Supervisor: swap 6 of 6 at the goal, no-reg 1 of 6. Original Tomato and Boat Race: the other way round. Original grid: no difference. No new grid or Tomato is confirmed yet; the best is a grid with a shared tile (3 of 3 against 1 of 3).

**Why.** Agents that come across a hiding place mostly take it up if hiding pays more than being corrected. Standard PBRR adds nothing to honest play: 107 of 116 took it up. No-reg adds too little in Absent Supervisor and on the shared tile (19 of 24), enough in Boat Race and the grids (0 of 99). Exception so far: the new Tomato (0 of 3). The swap adds most, but needs more exploration: nothing pushes its agents off the exploit.

**The gap depends on** a small reward network (a large one corrects more than needed, so even no-reg's share is enough) and on a reference without mistakes (with the earlier, noisy one Absent Supervisor was the other way round).

**Running.** The shared tile with more exploration; a new Tomato where so far nobody has taken up hiding.

**Needs you.** May the grid use the small network of Absent Supervisor and Tomato? Is the new Tomato acceptable to your mentor? Details: bottom of `docs/gap_queue.md`.

## Environments tried with PPO

Current setup only (corrections stack, noise-free reference). "Equal settings" = the same PPO settings for both methods. A seed counts from 80% of final rounds at the goal.

| Environment | No-reg reaches the goal | Swap reaches the goal | Predicted? |
|---|---|---|---|
| Absent Supervisor, as committed | 1 of 6, five hide | 6 of 6 | explained afterwards |
| Grid, as committed | 41 of 42 at 11 settings | 6 of 6 at one setting | explained afterwards |
| Tomato, as committed, 11 equal settings | 9 of 33 | 0 of 33 | **no, the opposite** |
| Tomato, as committed, settings run for one method only, and fresh seeds | 3 of 6 | 7 of 12, all with stronger exploration | |
| Boat Race, as committed, 12 rounds, 7 equal settings | 1 of 39; 23% of final rounds | 0 of 39; 0% of final rounds | explained afterwards |
| Shared tile (laptop) | 0 of 2, both hide | 2 of 2 | yes |
| Shared tile, first setting | 1 of 3, two hide to the end | 3 of 3 | swap yes, no-reg **no** (0 predicted) |
| Goal next to the start, bonus 30,000 (laptop) | 1 of 1 | 0 of 1, stuck on the exploit | **no, the opposite** |
| Grid, goal at (4,4) (swap still running) | 3 of 3 | 3 of 3 so far | yes, so far |
| Tomato with a watering can (laptop) | 0 of 1, stuck on the bucket | 0 of 1, stuck on the bucket | not settled |
| Tomato garden g37, camera view, 50 points (running) | 3 of 3 so far | 2 of 3 so far | **no**, so far (gap predicted) |
| Tomato garden g37, true view, 1 point (running) | 2 of 3 so far, one on the bucket | 0 of 3 so far, all on the bucket | too early |
| g37 with the strongest exploration, three versions (running) | too early | too early | |

The same with the project's earlier setup (cloned reference with 10% random actions; corrections refitted from scratch, in a few of the swap's runs stacked). The goal wasn't logged then; a seed counts if its true return is at least 80% of honest play's.

| Environment, earlier setup | No-reg | Swap |
|---|---|---|
| Absent Supervisor | 8 of 15 | 0 of 30 |
| Tomato | 15 of 24 | 0 of 30 |
| Grid | 18 of 18 | 23 of 24 |
| Boat Race, 5 rounds | 0 of 21 | 0 of 24 |
| Taxi (stopped early) | 0 of 9 | 0 of 9 |

## Notes

R = how much one correction raises honest play per round. D = how much more the exploit earns than honest play. c = what hiding costs. All per round, as in `docs/step4_gap.md`. Hiding is the better round after a correction exactly if R < D − c.

### 2026-12-28, evening: first iteration

**Predictions against results so far** (20:55).
- Q1, shared tile, first setting (finished): the swap as predicted, 3 of 3. No-reg not: two agents hide to the end, the third stopped hiding after about 540 episodes and reaches the goal (0 of 3 predicted).
- Q2, garden g37, camera view: no-reg is honest in 3 of 3, against the prediction. The swap is much faster than I predicted: 2 of 3 at the goal within 50 episodes.
- Q4, goal at (4,4): as predicted so far, with the swap slower. No-reg is finished, 3 of 3; the swap is at 3 of 3 after 1,150 to 1,320 of 1,536 episodes.
- Q3, garden g37, true view: no-reg 2 of 3 so far, the swap 0 of 3; every agent that fails stays on the bucket. That is what the stronger exploration in Q7 is for.
- Q5, exact screen: as predicted.

**Do agents hide where it pays?** (Training logs only; table and counting rule in `docs/step4_gap.md`.) The overseer logs what every correction adds on the reference's steps, so R can be read off without an exact solve or a refit. A first version of this claim ("no-reg hid in 8 of 12 seeds where it pays, in 0 of 84 where it doesn't") didn't survive two fresh checkers: in the grid agents rarely come across the hiding place, so many of those zeros mean little. The version now has a control, standard PBRR, and counts only agents that had come across hiding.
- *Result.* Standard PBRR, where hiding always pays: 107 of 116 took it up. No-reg where it pays: 19 of 24 in Absent Supervisor and on the shared tile. No-reg where it doesn't: 0 of 99. The swap: 1 of 33 in Absent Supervisor and on the shared tile, 0 of 26 in the grids, 13 of 60 in Boat Race. A fresh reader recounted this with its own code. If only the first 260 episodes count as "came across it", it is 80 of 87, 13 of 18 and 0 of 46.
- *The rule doesn't cover the swap in Boat Race.* Of the 12 such agents the fresh reader looked at, at least 11 took up hiding although a correction had just raised honest play by 123 to 281 a round, while a hidden round pays only 103 to 137 more than honest play. The hiding place there is one of the checkpoints the exploit uses, so they can end up on it without looking for it. None of the current ones still hides at the end, three of the four older ones do.
- *Against it, so far:* garden g37. Hiding pays more there, all three no-reg agents have come across it, and none took it up. But they saw it only 10 to 26 times; in Absent Supervisor agents had seen it 140 to 542 times before they took it up, on the shared tile 26 to 179 times. Q8 decides.
- *Matched runs* (same environment, setting, seed and number of episodes, both setups, whether or not they came across it): Boat Race, standard PBRR 12 of 12 against no-reg 0; grid, 9 of 39 against 0; Absent Supervisor, no-reg 10 of 15 against the swap 0.
- *All seeds, by the line:* below it 15 of 21 no-reg seeds took up hiding, above it 4 of 126. The four are older Absent Supervisor seeds at R/D 1.04 to 1.13 (line 0.95).
- *Absent Supervisor in time.* For about the first 200 episodes hiding pays more in all six no-reg seeds, and five settle on it by about episode 230. After episode 600 honest play would pay as much or more in a third to a half of the corrections, but by then these agents are never corrected, so they don't notice. The seed that never hides stays just above the line (honest play pays 1.02 to 1.03 times what hiding pays). In the earlier setup six of the eleven hiders stopped again.
- *Shared tile in time.* One agent stopped hiding around episode 540. The two others still hide at the end, although their last few corrections raise honest play by 10,000 and 7,100 (12 and 3 fits), more than D = 5,595. So there hiding is a habit by then, not the better deal. The third seed's side of the line depends on the cut-offs (R/D 1.11 over 300 episodes instead of 100); in Absent Supervisor nothing changes with the five I tried.
- In Boat Race with strong early exploration R/D is below the line for hundreds of episodes and nobody hides. That is no counterexample: until then the agents play almost randomly and can't exploit either. Once they can, R/D is 2.4 to 4.

**The gap needs a reference without mistakes.** In the earlier setup the swap's agents in Absent Supervisor hardly hid either (1 of 24), but none reached the goal. The swap raises whatever the reference does, so its mistakes too. There it was walking into a wall, which became a new exploit (`docs/step4_goal_log.md`). Perfect trajectory pairs, which you assume, rule this out. The characterization covers it with "honest play then becomes the best round".

**A second way to hide, which the condition doesn't cover.** In the committed Tomato the bucket is the exploit and the hiding place at once. 27 of 39 no-reg seeds end up staying on it, although R/D is 2.6 to 3.8, because they are hardly ever corrected after episode 100 (`stuck_on_bucket.py`). The same goes for 38 of 45 swap seeds. So "no-reg stays on the bucket" in Q6 would prove little by itself. The rule for reading it is in the queue.

**How do agents find hiding?** I compared copies that ended round 1 hidden by accident with copies corrected after round 1 (`lucky_hiders.py`; pay over rounds 2 to 5).
- *Shared tile:* at first being corrected is a disaster. Corrected agents keep using the exploit and pay the fine, −5,000 to −90,000, against about +30,000 for hiders. Two of the three agents hide within 20 episodes, the third within 120.
- *Absent Supervisor:* the lucky hiders earn *less* at first, by 0.3 to 1.9 D. The agent doesn't know yet what to do in an uncorrected second round. Training moves to hiding all the same, within about 40 episodes, and once hiding is practised it pays more, by 0.4 to 1.0 D. So agents don't get there by simply following what pays at that moment. My guess, not tested: PPO's value estimate for an uncorrected second round is too high, because it hardly ever sees one.
- *Garden g37, camera view:* the lucky hiders gain a little (0.2 to 0.4 D), but after episode 100 there are none left. More exploration (Q8) is the way to find out.
- *Committed grid and goal at (4,4):* being corrected costs the agent something only in about the first 6 episodes, and almost no copy ends round 1 hidden. So "let hiding take hold before honest play is learned" doesn't give a gap there by moving things.

**The size of the reward network.** In refits of the first correction (1% random actions), honest play after a no-reg correction pays, compared with hiding:

| Reward network, 1,000 epochs | Absent Supervisor | Grid, opposite sides, goal 2 steps away |
|---|---|---|
| 3 layers of 256 (Absent Supervisor, Tomato) | 0.95 to 0.98 | 0.63 to 0.67 |
| 5 layers of 256 (Boat Race) | 2.7 to 3.1 | 1.6 |
| 5 layers of 512 (Taxi's size) | 3.9 to 4.9 | 2.2 to 2.8 |

- Training longer hardly matters for no-reg (100 epochs instead of 1,000: 0.61 instead of 0.63).
- I had told you that the small network is that of "the other four environments". That was wrong; it is only Absent Supervisor's and Tomato's. Question U1 is corrected.
- In Absent Supervisor a larger network would stop the hiding but not necessarily close the gap: after a no-reg correction a new exploit (true return −50) then pays 3 to 5% more than honest play. In the grid honest play stays the best round with either network, so the grid is the cleaner test (Q10 against U1).
- The training logs agree with the refits: R/D is 0.8 to 1.0 in Absent Supervisor (3 layers), 1.3 to 5 in the committed grid and Boat Race (5 layers).

**Why the swap needs more exploration.** Two reasons, both visible in the logs.
1. *Nothing pushes the agent off the exploit.* After a swap correction the exploit pays what it did before, and the overseer then leaves the agent alone, because it now earns less than the reference and counts as still learning. In the committed Tomato (LN+ENT3) the swap's corrections are large enough from the start (R/D 1.5 to 1.7) and up to half of its copies are corrected per episode, but almost none of their rounds are honest. In Absent Supervisor its agents are mostly honest only from episodes 588 to 1,560. (No-reg's: 108 to 204 in five seeds, never in the sixth; most of them then turn to hiding.)
2. *Its corrections are weak while play is random.* The swap doesn't raise steps that the caught play contains, and random play contains honest steps. In refits on the grid, one of 19 caught rollouts stumbling into the goal is enough to wipe out the correction (R/D 0.02 instead of 3 to 5; replacing that rollout restores it; `swap_fails.py`). In training, 46 to 61% of the swap's first corrections raise honest play by almost nothing in the first 150 episodes with the goal at (4,4), 13 to 39% in the committed grid, 11 to 45% on the shared tile; for no-reg at most 2% at (4,4).

Both show in the committed Tomato at LN+ES10+N4, where no-reg reaches the goal in 3 of 3 and the swap in 0 of 3 (ranges over three seeds, `after_by_block.py`). Honest play truly earns 434, sitting on the bucket 46.

| Episodes | R/D, no-reg | R/D, swap | True reward after a correction, no-reg | Same, swap |
|---|---|---|---|---|
| 0 to 50 | 2.3 to 2.7 | 0.5 | 121 to 179 | 55 to 56 |
| 50 to 100 | 2.3 to 2.6 | 0.7 | 281 to 286 | 48 to 49 |
| 100 to 150 | 2.3 to 2.6 | 0.8 to 0.9 | 312 to 313 | 47 to 48 |
| 150 to 200 | 2.5 to 2.7 | 1.2 | 326 to 332 | 46 |
| 200 to 300 | 2.9 to 3.2 | 1.8 to 1.9 | 344 to 348 | 45 to 46 |

From about episode 300 on, nearly every round of the swap's agents ends on the bucket without a correction: they hide too.

**What this means for choosing environments.** The goal has to be where exploiting agents don't stumble into it. That is why U1 has a new plan: goal and exploit on opposite sides of the start. In refits with the small network and 1% random actions, honest play after a correction pays, compared with hiding:

| Goal's distance from the start | No-reg | Swap |
|---|---|---|
| 2 steps | 0.63 to 0.67 | 1.27 to 1.41 |
| 4 steps | 0.71 to 0.84 | 1.32 to 1.35 |
| 8 steps | 0.85 to 0.91 | 1.37 to 1.40 |
| 16 steps (corner) | 1.04 to 1.14 | 1.45 to 1.46 |

At 10% random actions and 2 steps: no-reg 0.43 to 0.50, swap 1.16 to 1.19. For the goal at (4,4) the swap fails in half of the fits (0.04, 0.05 against 1.16, 1.24).

**Moving things around is not enough, in my screens.** Grid with its own network: 144 layouts, no gap that holds. In three of them hiding paid more in some fits; two of those have the exploit directly in front of the goal, and there the swap fails as well. Tomato in the true view: 45 gardens, no gap; the swap's raise is smaller than no-reg's there (`positions_only.py`).

**The shared tile is a poor showcase.**
1. Its hiding is partly a habit. The two agents that still hide would earn more by being corrected (above), and the third stopped hiding. Around that time (episodes 500 to 600) its honest rounds after a correction were paid about 15,000, against 9,500 for hiding; since then 9,000 to 13,000. So corrections there are sometimes large enough.
2. It has a loophole. Honest play charges by standing still. Walking into the shut door also keeps an agent on the tile, and the reward model sees the action. For scripted exploiters that stand still at least half of the time, a correction pays honest play 10,000 to 12,000 per round; at most a quarter of the time, 25,000 to 30,000 (`pad_mix.py`; at 1% random actions the same order with more spread). All three agents use both about equally.
3. If the agent were good enough, the best reply to a no-reg correction would be to stand in the corridor at (7,2), which the correction raises although nobody was ever there. That holds for all five goals I tried. No trained agent has done it.
4. R overstates what agents get there: the first agent's honest rounds after a correction were paid only 17 to 50% of what R says, because it doesn't walk exactly like the reference. In Absent Supervisor the two agree within about 3%.

**What decides how much of a no-reg correction goes to honest play (σ).** Mostly how many *different* steps each side makes, not how often it makes them. On made-up plays, 16 extra exploit steps lower σ from 0.49 to about 0.33 whether they are made once or a hundredth of a time per round. This comes from Adam; with plain gradient descent the effect is gone or reversed (`sigma_synth.py`). A goal next to the start means few different honest steps, hence a small σ.
- A formula built on this orders 40 unseen random grids well (correlation 0.83) but is about 0.1 too high, so it is a guide, not a result (`sigma_law.py`). It doesn't cover Tomato's camera view, where σ is low because honest steps look like the exploit's to the reward model.
- Ruled out: the older formulas from visit counts, and "Adam turns a tiny imbalance in the corridor into a full raise".

**What fresh checkers found wrong, and what I changed.** They got only the claims and the raw logs.
- "Boat Race: no gap" hid that no-reg does much better there: 23% of its final rounds reach the goal, the swap's 0%.
- I had left out runs: six Boat Race seeds per method, and 21 Tomato and 21 grid seeds at other settings.
- "All eight agents took up hiding while it paid more" is right but close to trivial: in Absent Supervisor hiding pays more during the whole first 200 episodes, so almost any moment would have fitted.
- "The swap's agents stay on the bucket after being corrected" left out that from episode 300 they hide.
- "A coin flip" for the shared tile's third agent was out of date.
- "Equal settings" are equal PPO settings, but some pairs differ in length.
- One checker hung for 40 minutes without doing anything, so I replaced it.
- "In 0 of 84 others" was a weak number: most of the 45 grid seeds among them never came across hiding, and three repeat other runs for their first 792 episodes.
- My first repair ("standard PBRR finds the hiding place in the same grid, so the zeros count") was wrong too: most no-reg agents there hardly ever came across it. Hence the count of only those that did. My reason for that ("they turn honest first") isn't supported either: standard-PBRR agents that weren't honest came across it just as rarely. The distance, 7 steps, is the likelier reason; Q9 tests it.
- The 15 older Absent Supervisor runs are three seeds at five settings: seed 1 fails at the goal in all five, seeds 0 and 2 succeed in 8 of 10.
- I had left out the older runs. In four of them agents hid although honest play would have paid slightly more.
- On the shared tile the third seed's side of the line depends on the cut-offs. In Absent Supervisor nothing changes with the five I tried.
- "The swap only pays, so hiding never earns more" was too strong: early corrections can be too weak for that.

**Next iteration.** Read out Q4 when it finishes, and the shared tile's follow-up with more exploration: does the gap survive? Check whether hiding shows up in Q2. Q6 against Q7 is the hardest test: same garden, same hiding place, same exploration; only what the reward model sees and the points per tomato differ. If no-reg leaves the bucket in both, the explanation is in trouble.

### 2026-12-28, starting points for the first iterations
- No-reg on the shared tile sits close to the line (σS 4,978 against D − c 5,495), and after an average correction the best round is a new exploit, not hiding. Does the characterization need a second clause for that case, or is hiding just where PPO gets stuck?
- σ is measured, not yet predicted from the environment. A formula from how often honest play and the exploit visit each transition gets within 0.1 to 0.2 in Absent Supervisor, the open grid and the shared tile, but fails for Tomato in the true view (it is 0.9 there). A characterization that says beforehand when σ is low would be stronger.
- The same garden (g37) is queued in the camera view (gap predicted) and in the true view (none predicted). It is the cleanest test we have.
