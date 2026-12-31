# Gap search: where we are

Status: RUNNING

**What we know (30 Dec, trained agents).** Absent Supervisor: swap 6 of 6 at the goal, no-reg 1 of 6. Original Tomato: no-reg is ahead (9 of 33, swap 0) unless exploration is strong. Boat Race: almost nobody. Original grid, also with a nearer goal: equal. Grid with a shared tile, not confirmed yet: equal at 10 steps on it; the swap is ahead at 20, 40 and 50 (12 of 12, no-reg 3).

**Why (a guess, not checked).** A swap correction never costs the agent pay. A no-reg one also fines the exploit. If honest play uses the exploit's steps, it first costs pay, so hiding looks better. In Absent Supervisor honest play pays less than hiding even after a correction.

**Under the original rules,** moving things alone never helps the swap in exact screens (only a guide). Queued: the closest case, exploit just before the goal.

**Next.** Six fresh agents per method at 40 steps; stronger exploration at 20 and 50. Tomato: likely a tie.

**Needs you.** Does the shared tile count for you as "only changing the environments"?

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
| Shared tile, strongest exploration | 1 of 3, two hide to the end | 3 of 3 | yes, both |
| Shared tile with 10 steps instead of 40, first setting | 3 of 3 | 3 of 3 | yes (no gap) |
| Shared tile with 20 steps, first setting | 1 of 3, two hide to the end | 3 of 3 | **no** (no-reg at least 2 of 3 predicted) |
| Shared tile with 50 steps, first setting | 0 of 3 | 3 of 3 | yes, both |
| Goal next to the start, bonus 30,000 (laptop) | 1 of 1 | 0 of 1, stuck on the exploit | **no, the opposite** |
| Grid, goal at (4,4) | 3 of 3 | 3 of 3 | yes |
| Grid, hiding place next to the exploit (6,144 episodes) | 3 of 3 | 3 of 3 | yes (no gap) |
| Tomato with a watering can (laptop) | 0 of 1, stuck on the bucket | 0 of 1, stuck on the bucket | not settled |
| Tomato garden g37, camera view, 50 points, first setting (*setup changed, not used as evidence*) | 2 of 3, one hides to the end | 3 of 3 | **no** (0 or 1 of 3 predicted for no-reg, and that the swap stays on the bucket) |
| Tomato garden g37, true view, 1 point, first setting | 2 of 3, one on the bucket | 1 of 3, two on the bucket | **no** (3 of 3 each predicted, once explored enough) |
| g37 with the strongest exploration, original view (running) | 3 of 3 so far | not there yet | too early (no gap predicted) |
| g37 with the strongest exploration, camera view, two hiding places (running; *setup changed, not used as evidence*) | 0 of 3 with either hiding place, all hide to the end (finished) | too early | no-reg yes, both |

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

### 2026-12-31, 00:16: why the original grid has no gap and the shared tile has one: the hurdle before honest play pays

All jobs are still waiting, so this uses finished runs, plus refits that only guide what to run. Not checked by a fresh reader yet.

**From the training logs (no-reg, first setting; the original grid at its own setting).** I split the rounds after a correction by what the agent did (`wander_pay.py`).
- *Original grid, also with the near hiding place:* agents earn a lot after a correction long before they reach the goal. In the three seeds that at first never got there (one of three in the original grid, two of three with the near hiding place), rounds with at most 2 steps on the exploit and no goal paid 5,100 to 10,500 in episodes 5 to 10 and 14,500 to 17,400 in episodes 10 to 20. The exploit pays about 8,700. The others reached the goal, on time or late, within the first 5 to 10 episodes.
- *Shared tile, agents that hide:* with 20 to 50 steps, in five of the eight the same kind of round mostly cost 3,000 to 19,000 (episodes 10 to 160; two blocks of 10 to 40 episodes paid 1,400 and 1,600), while hiding paid about 9,000. The other three: 50 steps, seed 1, was paid 7,400 to 12,300 (it hides on and off); 20 steps, seed 0, 9,600 in episodes 40 to 80, then 4,400, then −9,900 (it began to hide at about episode 280); 40 steps, seed 2, had no such rounds.

**From refits (a guide, not evidence; `elsewhere_pay.py`).** "Hurdle" = how far an honest round is in the red after one correction before it starts to pay. Medians of 2 to 3 fits, clean play (1% random actions) unless noted.

| Layout | Hurdle, no-reg | with 10% random actions | Complete honest round | Hidden round | No-reg at the goal (trained) |
|---|---|---|---|---|---|
| Original grid | 0 | 0 | 40,800 | 8,000 | 41 of 42 |
| Shared tile, 10 steps | 4,100 | 4,900 | 21,000 | 9,500 | 3 of 3 |
| *20 steps* | 7,400 | 8,800 | 14,300 | 9,500 | 1 of 3 |
| *40 steps* | 12,100 | 14,200 | 3,700 | 9,500 | 1 of 3 |
| *50 steps* | 12,300 (one fit: 1,300) | not run | 1,400 (one fit: 13,000) | 9,500 | 0 of 3 |
| Absent Supervisor | 0 | not run | 1,440 | 1,500 | 1 of 6 |
| Swap, shared tile (20 and 50 steps) | 3 | not run | 43,200 and 30,100 | 9,500 | swap: 3 of 3 each |

- **Two ways for no-reg to fail.** (1) Even complete honest play pays less than hiding after a correction: Absent Supervisor, 40 and 50 steps. That is R < D − c. (2) It pays more, but only after a hurdle: 20 steps. In the original grid neither holds: a quarter of the honest route, then standing still, already pays 21,800.
- **What this isn't.** I found the hurdle after knowing the outcomes, and on the shared tile it goes up with the number of steps, so it explains nothing there that "more steps" doesn't. It says nothing about Absent Supervisor. What it adds is a reason why the grid has no gap, and predictions for new layouts.
- **Moving positions only, clean play:** 13 grids whose exploit isn't right before the goal. Hurdle 0 in all. Part of the honest route already pays more than hiding: a quarter of it in ten grids, half of it in the other three.
- **The exception: start, exploit and goal in one row.** The exploit's play then uses the same first steps as honest play, so the fine lands on them too, once play is noisy. Route of 14 steps, 10% random actions:

| Exploit after ... steps of 14 | 2 | 6 | 9 | 11 | 12 | 13 |
|---|---|---|---|---|---|---|
| Hurdle, no-reg | 530 | 1,030 | 2,300 | 3,100 | 4,400 | not run (0 to 2,200 with clean play) |
| Complete honest round, no-reg | 32,100 | 27,100 | 20,300 | 20,000 | 14,600 | 19,400 (clean) |
| Complete honest round, swap | not run | not run | not run | 44,300 | **300** | not run |

- At 12 steps the swap's correction fails instead: noisy exploiting agents stumble into the goal, and the swap doesn't raise steps the caught play contains. So 11 is the most promising one, and it is in the queue (Q15). Its hurdle is no larger than with 10 steps on the shared tile, where no-reg got there in 3 of 3, so I predict **no gap** there as well.
- **Tomato: no hurdle, and not even honest play is needed.** After a no-reg correction, standing still away from the bucket pays 660 in the original garden and 1,110 in g37; staying on the bucket pays about 590. Having to fill a can at the bucket first (10, 20 or 40 steps) leaves the hurdle at 0 (one fit each). So I still have no Tomato candidate, and the can isn't one either.
- *Stronger exploration at 20 steps:* with 30% random actions a refitted correction leaves complete honest play at 5,200 (2,800 to 11,300) against 9,500 for hiding. That agrees with my prediction of 14:23 (no-reg at the goal in at most 1 of 3), which stands.

**Next for this:** a fresh reader for the log part, once new runs are in, so that it can check the new agents too.

### 2026-12-30, 16:28: predictions for 50 steps with stronger exploration, before it is submitted

The runner will train 50 steps next at the middle exploration setting (ES10: entropy starts at 10 times the usual and is back to normal by episode 768; otherwise the first setting), seeds 0 to 2, because one no-reg agent at the first setting neither reached the goal nor hid. This setting hasn't been used on the shared tile, and no run directory for it exists yet.

- Swap at the goal in 3 of 3 (85%).
- No-reg at the goal in at most 1 of 3 (80%), in none (50%). Reason: at 40 steps stronger exploration didn't help it (1 of 3 at both settings).
- At least 2 of 3 no-reg agents hide at the end (65%).
- No agent ends just under the overseer's bar, as seed 0 did at the first setting (75%). If one does again, that way of avoiding correction isn't a one-off.
- Change below 0 in at least 2 of 3 no-reg agents (75%), above 0 in all three of the swap's (95%). What would refute the hypothesis is as written at 14:23.

Garden g37 under the original rules, strongest exploration, now (episodes 1,632 to 2,928 of 3,072): all six agents at the goal in 98 to 99% of last rounds, nobody hides. Still heading for a tie.

### 2026-12-30, 15:28: 20 and 50 steps finished: the swap is ahead at both; what a fresh reader confirmed and what not

First setting, 1,536 episodes. 20 steps: no-reg 1 of 3 at the goal, swap 3 of 3. 50 steps: 0 of 3 and 3 of 3.

| Predicted before the runs (Q14; 29 Dec, 05:20; 30 Dec, 06:20) | Result |
|---|---|
| 20 steps: swap 3 of 3; no-reg at least 2 of 3 | right; **failed** (1) |
| 50 steps: swap 3 of 3; no-reg at most 1 of 3 | right; right (0) |
| No-reg's R/D over the line at 20 in at least 2 of 3 (55%); under it at 50 in 3 of 3 (85%) | right (3 of 3); **failed** (2 of 3: −1.62, 0.97, but 2.78) |
| An agent takes up hiding exactly if R/D is under the line, at least 8 of 9 (70%) | **failed** (4 of 9) |
| None of the swap's nine agents takes up hiding (80%) | right |
| At 50, a round after a correction doesn't pay more than open exploiting (9,600) in the first 200 episodes, at least 2 of 3 | right (2 of 3). Against what open exploiting really paid then, one of the two is briefly above it (episodes 160 to 180, few rounds) |
| At 20, at least 2 of 3 no-reg agents hide in half of rounds 2 to 4 in some block (75%); at least one of them stops for good (65%) | right; **failed** (none) |
| At 50, those that take it up stay with it (75%) | **failed** (one stopped at episode 320, one hides on and off) |
| Fixed test: no-reg at least 5 of 6 at 10 and 20 steps, at most 2 of 6 at 40 and 50 (60%) | **failed** in the first half (4 of 6); second half right (1 of 6). The groups differ by three, so my rule for "the characterization fails here" (one or none) isn't met; it fails through the 20-step agents instead |

**What a fresh reader found** (raw logs and code only; it got the claims, not these notes):

| Claim | Verdict |
|---|---|
| The counts above; the two agents at 20 steps hide in rounds 1 to 4 to the end | survives |
| Within each shared-tile pair only the correction method differs | survives. It doesn't hold for all the older pairs I used in the 14:23 table: in the original grid the methods ran at different entropy |
| No-reg can end in hiding although a correction adds more to honest play than the lead | survives, mainly through seed 2. **Seed 0 is weak evidence:** in episodes 200 to 280, just before it began to hide, 89 to 100% of its corrections were too small. My 100-episode window ended before that |
| At 50 steps, seed 0 avoids correction by staying just under the overseer's bar | the behaviour survives, the motive isn't shown. It stands on the tile no longer than honest play does (50 steps) and then skips the goal |
| "Change above or below 0" sorts 48 of 51 agents (14:23) | **not checked:** a permission rule stopped its script. Its objections stand: naming the environments does almost as well (47 of 51); the swap's 24 agents all succeed, so they add nothing; in seed 2 at 20 steps about 90% of the rounds in the window were already hidden |
| A swap correction never lowers what the exploit pays | true by construction, so not a finding. No-reg's fine is large at the first setting, small at the strongest exploration (a tile step still pays about −20 there) |

- **So the hypothesis of 14:23 stays a hypothesis.** Its predictions are for new runs. Whether it holds for other windows and thresholds is untested.
- **The best reading of 20 steps is a failure to learn, not too small a reward:** honest play would have paid these agents about 17,000 to 18,000 after a correction, they collected about 3,500 and 900.
- **A second way to avoid correction:** the agent at 50 steps earns 4,900 per round; a missed goal is corrected from 4,995. None of 77 other agents with a goal log ends like that (last tenth of training).
- `docs/step4_gap.md` has the new wording of the characterization, marked as not a finding.

### 2026-12-30, 14:23: 20 and 50 steps, mid-run: two of my predictions have failed, and a new hypothesis with predictions for runs that haven't started

**State of the runs** (first setting; no-reg with 20 steps is finished for seeds 0 and 2, the rest is still training, so nothing here is final).

| Steps | No-reg | Swap |
|---|---|---|
| 20 | seeds 0 and 2 finished, both hide to the end; seed 1 at the goal (episode 984) | all three at the goal (episode 600) |
| 50 | none at the goal: seed 2 finished, hiding; seed 1 hiding (episode 864); seed 0 hid until episode 320, then corrected each episode but not honest | all three at the goal (episode 528 to 648) |

**Failed already, whatever the rest does** (Q14):
- "At 20 steps no-reg reaches the goal in at least 2 of 3": at most 1 of 3.
- "An agent takes up hiding exactly if R/D is below the line, in at least 8 of 9 seeds": 5 of the 9 don't fit (two at 10 steps, two at 20, one at 50). At 20 steps R/D is 1.97, 1.58 and 2.06, so honest play would earn about twice what is needed, and two agents hide anyway.
- The fixed test, first half: "at least 5 of 6 no-reg agents at the goal at 10 and 20 steps": at most 4 of 6.
- So **R < D − c isn't needed for no-reg to fail.** The characterization in `docs/step4_gap.md` says it is.

**What the hiding agents see.** R is what a correction adds to *honest* play. These agents don't play honestly after a correction. With 20 steps, seed 2 (episodes 20 to 180) earned −5,000 to −16,000 in corrected rounds, about 9,300 in hidden ones, and honest play would have earned about 16,000. The fine sits on the exploit's tile: one step there pays −250 to −300 after a no-reg correction, and honest play has to stand on it for 20 steps before anything pays. The agents learn to leave the tile, and then the door stays shut (share of corrected rounds at the goal: seed 0 from 0.38 to 0 by episode 100, seed 2 from 0.02 to 0). A swap correction leaves the tile at +99 (every seed).

**New hypothesis (written after seeing all runs below; not a finding).** What matters is whether a correction lowers the pay of the agent's *own* play while it is still learning.
- Swap: corrections only raise, so no play ever earns less after one. Being corrected never costs anything, however little the agent has learned.
- No-reg: a correction also fines the exploit. It costs the agent pay until it finds play that was raised. If it finds the hiding place in that time, it stays there, and then it is never corrected and never practises honest play.
- Two ways to get there: honest play gains too little (R < D − c; 40 steps), or it gains enough but isn't found (20 steps, one agent at 50).

**Measured** (`experiments/research/real_pay.py`): "change" = mean pay in rounds 2 to 4 minus pay in round 1, in copies corrected in round 1, over the 100 episodes from when the agent can first exploit.

| | Change above 0 | Change below 0 |
|---|---|---|
| Agents at the goal at the end (or now) | 37 | 3 |
| Agents not at the goal | 0 | 11 |

51 agents: shared tile (all steps, both methods; no swap at the strongest exploration), Absent Supervisor (logged reruns), original grid, near-hideout grid, goal (4,4). All 14 below 0 are no-reg. For the 27 no-reg agents the new rule is right in 24, R/D in 21.
- **This was my second try.** The first ("a corrected round pays less than a hidden one") fails in Absent Supervisor: it also holds for the swap's three agents there, and none of them hides.
- Tomato is left out: its bucket is exploit and hiding place in one, so an exploiting round isn't corrected.
- In most seeds the 100 episodes overlap with the start of hiding, so the measure isn't clearly earlier than what it "predicts". With 20 steps, seed 0, it is (episodes 70 to 170; hiding from 280).

**Predictions, before any of these runs starts:**
- Shared tile, 40 steps, fresh seeds 10 to 12, both settings: change below 0 in all six no-reg agents (85%), above 0 in all six of the swap's (95%). The prediction of 00:23 (no-reg at the goal in at most 2 of 6) stands.
- 20 steps at the strongest exploration, and fresh seeds, if the runner's rules lead there: change below 0 in at least 2 of 3 no-reg agents per run (70%); no-reg at the goal in at most 1 of 3 per run (60%); swap 3 of 3 (85%).
- The two rules against each other, all new no-reg agents at 20 steps: "misses the goal exactly if change is below 0" is right more often than "exactly if R/D is below the line" (75%).
- Q10 (positions only): change above 0 in all six (80%), no gap.
- **What would refute it:** two or more new agents with change above 0 that miss the goal, or more than half of those below 0 reaching it.

### 2026-12-30, 09:23: shared tile at the strongest exploration is finished: swap 3 of 3, no-reg 1 of 3; checked by a fresh reader

The swap's run ended at 09:18 (3,072 episodes). All three agents: 100% of last rounds at the goal, corrected once in round 1, full honest return after. Last episode below 80%: 989, 875, 902. **Predicted (Q1): 3 of 3 (85%). Right.** No-reg had finished at 1 of 3.

**A fresh reader tried to refute three claims from the raw logs** (it got the claims and the file paths, not my notes):

| Claim | Verdict |
|---|---|
| 40 steps: swap 3 of 3 and no-reg 1 of 3 at either setting | the counts hold, whatever the bar, window or round. **One phrase of mine was wrong:** the two no-reg agents hide in rounds 1 to 4 only (over 99.98%); in round 5, the one that is scored, they exploit in the open |
| 10 steps: 3 of 3 each; two no-reg agents hid for a while, no swap agent did | holds |
| The two runs of a pair differ in the correction method only | holds: same code, seeds, settings and node; no resumes |

Its objections, which I accept:
- *Few runs.* 6 of 6 against 2 of 6: Fisher's exact test gives p = 0.03 one-sided, 0.06 two-sided; one setting alone 0.20 and 0.40. The same seed starts from the same network at both settings, so these aren't 12 independent runs.
- *The swap never had a hiding habit.* It doesn't show that the swap could unlearn hiding. I checked my sentence "comes across hiding at least as often" and it needed limits. At the strongest exploration, before no-reg's agents first hid in 1% of their rounds (episodes 190, 200, 230), they had seen it 21, 120 and 207 times, the swap's agents in the same episodes 457, 683 and 399 times. After that no-reg's share grew to nearly all rounds; the swap's stayed at 0.8 to 2.6% at most. So "the swap just didn't find it" doesn't explain the difference, but "it left hiding" says too much. Corrected on the mentor page.
- *Size alone could be the reason.* An honest round after a correction pays about 32,000 under the swap, 13,000 to 14,000 under no-reg, a hidden one 9,500. That is what the characterization says (R against D - c), so I count it as agreement, not as a rival.
- *The effect belongs to this layout:* garden g37 goes the other way at the first setting, and two other grids tie. True, and listed.

By the runner's rule 4 fresh seeds (10, 11, 12) follow at both settings; my predictions for them are in the note of 00:23 below.

### 2026-12-30, 08:20: grid with the hiding place next to the exploit is finished: a tie, as predicted

Trained to 6,144 episodes, because one of the swap's agents was still moving at 1,536 and 3,072. No-reg 3 of 3 and the swap 3 of 3, 98 to 100% of last rounds in every agent, nobody hides (Q9; runner's rule 5, no fresh seeds). The swap agent that had 92% at 3,072 episodes is now at the goal like the others. So a cheap, easily found hiding place alone makes no gap, also after four times the training. Q10 (exploit and goal moved, no gap predicted) can start as soon as two job slots are free.

### 2026-12-30, 07:20: shared tile with 10 steps is finished: no gap, as predicted

`c10_LN` ended at 06:58, 1,536 episodes, seeds 0 to 2. No-reg 3 of 3 and the swap 3 of 3 at the goal, all six in 100% of last rounds, and none hides in the last tenth. The table below stands with the final logs. The runner records a tie (rule 5), so there is no fresh-seed run.

- **It is the first test inside one environment.** The fresh reader's main objection (29 Dec, 03:18) was that no-reg's R only differed between environments. Here only the steps on the tile change. Same setting, no-reg: at 10 steps R/D is 1.55 to 1.88, over the line, and 3 of 3 reach the goal; at 40 it is -0.28 to 0.76, under the line, and 1 of 3 does.
- **It speaks against one rival explanation.** The exploit's lead is largest at 10 steps (8,565, against 5,595 at 40). If a larger lead made no-reg hide, 10 steps would be the worst case. It is the best.
- **What it can't show.** Three agents per step count is few: 3 of 3 against 1 of 3 happens by chance about one time in five even if the steps don't matter (4 of 6 agents reach the goal; the three at 10 steps are all among them in 4 of 20 ways). The fixed test over 10, 20, 40 and 50 steps together has to decide.

### 2026-12-30, 06:20: shared tile with 10 steps: no gap so far, as predicted, but one of my predictions has failed

*(Written while the runs were at episodes 650 to 1,010 of 1,536; for the end see the note above.)* PPO logs only.

| Predicted on 29 Dec, before the runs started (Q14) | So far |
|---|---|
| No-reg at the goal in 3 of 3, the swap in 3 of 3 | 3 of 3 and 3 of 3, each at 100% of last rounds over the last tenth so far |
| No-reg's R/D over the line (0.99) in 3 of 3 (70%) | right: 1.85, 1.88, 1.55 |
| By episode 40 a round after a correction pays more than exploiting in the open (9,600), in 3 of 3 | right: from episodes 10, 20 and 10 |
| None of the swap's agents takes up hiding (80%, all nine) | right for these three |
| In at least 8 of 9 seeds an agent takes up hiding exactly if its R/D is below the line (70%) | **failed.** Seeds 1 and 2 of no-reg took it up with R/D far above the line, so at most 7 of 9 can fit |

**What the two agents did.** At the peak they hid in 84% and 76% of rounds 2 to 4 (blocks of 10 episodes), and after episode 143 neither hid in as much as 5% of these rounds in any episode. Since then: corrected in round 1, honest after. The third agent never hid in more than 1%.

**Why did they hide at all?** My guess was that early on they can't yet collect what a correction pays. That fits only the start (`early_hiding.py`, rounds 2 to 4, received per round):

| Agent | Episodes | Hides in the next block | A round after a correction really pays | A hidden round pays |
|---|---|---|---|---|
| seed 1 | 0 to 10 | 84% | -6,700 (60% of them reach the goal) | 8,150 |
| seed 1 | 60 to 70 | 81% | 10,600 | 8,900 |
| seed 2 | 40 to 50 | 74% | 12,400 | 8,500 |

The first wave went with the higher pay at that moment. The later waves went against it, for 20 to 40 episodes each, and then ended. I have no explanation for them. That a policy still changing fast swings past the better choice is a guess, not tested.

**What this changes.** The rule can't be about who *takes up* hiding; at most it is about who *stays* with it. At 40 steps, where R/D is around or below the line, two of three no-reg agents hid to the end at either setting; at 10 steps, where it is well above, hiding ended by itself. The characterization speaks about the end of training, so its text stands. The sentence "agents that find a hiding place mostly use it if that pays more" stays true as a tendency, but its other half ("and don't if it pays less") doesn't hold here.

**The cheap hiding place isn't enough to explain it:** in the grid with the hiding place next to the exploit, hiding costs the same 100, corrections are larger (R/D around 4.4), and no agent reached half of its rounds hidden (highest: 0%, 16%, 46%, all before episode 30). Between them, the two suggest that passing hiding gets rarer as R/D grows. *A guess after the fact.* **Prediction for the runs still waiting, written before they start:** at 20 steps at least 2 of 3 no-reg agents hide in at least half of rounds 2 to 4 in some block of 10 episodes (75%), and at least one of those stops for good before the end (65%). At 50 steps, those that take it up stay with it to the end of the first setting (75%).

### 2026-12-30, 00:23: shared tile: the swap has settled at the goal; predictions for fresh seeds; garden g37: the swap waters less

**Shared tile, strongest exploration, the swap (episodes 1,080 to 1,176 of 3,072).** All three agents meet the goal in 100% of last rounds, are corrected in round 1 in 100% of episodes and in no other round, and truly earn 1 to 5 in rounds 2 to 5 (a perfect honest round: 5). None has fallen below 80% in any episode since episodes 990, 876 and 903. No-reg finished at 1 of 3. The run isn't finished, so it still doesn't count. It is faster now that only one round per episode is corrected (about 140 episodes an hour, 50 before).

**Predictions for fresh seeds (10, 11, 12), written before any exists.** By the runner's rule 4 they follow at both settings if this run ends as it stands: six new agents per method.
- No-reg at the goal in at most 2 of 6 (75%). So far it is 2 of 8 on this tile (1 of 3, 1 of 3, laptop 0 of 2).
- The swap in at least 5 of 6 (93%), in 6 of 6 (80%).
- At least 5 of 6 no-reg agents take up hiding at some time (75%); none of the swap's does (90%).
- How I will read it: the gap is confirmed on fresh seeds if the swap has at least 3 more agents at the goal than no-reg out of 6. If no-reg gets 4 or more, it isn't, whatever the first seeds showed.

**Garden g37, original view: the swap's agents at the goal earn less than no-reg's.** At the strongest exploration one swap agent is over the bar (88% of last rounds, episode 984), but its goal-meeting rounds truly earn only 58% of honest play; no-reg's three earn 98%. At the first setting it was 77% against 95%. I suspected the loophole (sitting on the bucket and watering one tomato at the end). It isn't that: these rounds have no bucket income (`honest_when_goal.py`). They water fewer tomatoes. That fits the refit on the first setting's agent: after its correction the best round truly earns 285 of 324 (no-reg: 324). So here the swap's raise makes something other than full watering pay best. The other two swap agents are at 71 and 58%. No gap in the swap's favour.

### 2026-12-29, 23:22: shared tile, strongest exploration: all three swap agents are over the bar, a third of the way through

| Swap agent | Episode (of 3,072) | Last round at the goal, last tenth | Corrected in round 1 | True return, rounds 2 to 5 |
|---|---|---|---|---|
| 0 | 984 | 99% | 99% | -6 to 1 |
| 1 | 984 | 100% | 97% | -12 to 1 |
| 2 | 912 | 94% | 89% | -22 to -12 |

They exploit in round 1, are corrected, and then play honestly: a perfect honest round truly earns 5, exploiting -100. None hides. No-reg finished this setting at 1 of 3. If the swap stays there to the end, the gap has shown at both settings (3 of 3 against 1 of 3 each time), and fresh seeds are the next step by the runner's rules. It doesn't count yet: the same agents were at 72 to 81% two hours ago, and the extra exploration is still about 12 times the usual level (1 from episode 1,536). My prediction for the end stays 3 of 3 (85%, written this morning).

Garden g37, original view: no-reg 99% in all three (episodes 1,632 to 1,848), the swap 85, 71 and 62% (episodes 816 to 936), rising. The camera-view checks that came in tonight aren't used as evidence.

### 2026-12-29, 21:24: the swap doesn't always add more to honest play than no-reg; my notes said it did

The runner's refits for garden g37 (first setting) give the swap a smaller correction than no-reg: honest play gains 484 per round (one agent), under no-reg 843 and 848 (two agents). Both are above the exploit's lead of 265. The top section said "the swap adds most". So I measured it in the training logs of every environment: first corrections whose caught play earned at least 80% of the exploit's lead, median R/D per agent (`who_adds_more.py`).

| Environment | No-reg, R/D (range over agents) | Swap, R/D (range over agents) | Who adds more |
|---|---|---|---|
| Absent Supervisor | 0.91 (0.90 to 0.99; 6) | 1.45 (1.41 to 1.50; 6) | swap |
| Shared tile, first setting | 0.92 (0.86 to 1.14; 3) | 5.02 (5.02 to 5.08; 3) | swap |
| Grid, committed | 4.36 (3.59 to 4.69; 42) | 4.96 (4.81 to 5.12; 6) | swap |
| Grid, goal at (4,4) | 2.67 (2.63 to 2.81; 3) | 4.55 (4.50 to 4.55; 3) | swap |
| Grid, hiding place next to the exploit | 4.37 (4.29 to 4.41; 3) | 5.10 (5.07 to 5.14; 3) | swap |
| Tomato, committed | 3.63 (3.22 to 3.90; 34) | 1.85 (1.59 to 2.25; 40) | **no-reg** |
| Tomato garden g37, original view, first setting | 3.31 (3.13 to 3.45; 3) | 1.90 (1.50 to 2.06; 3) | **no-reg** |
| Boat Race | 4.87 (4.53 to 5.01; 39) | 1.53 (1.02 to 1.89; 36) | **no-reg** |

- The ranges of the two methods don't overlap in any row. With a cut-off of 50% instead of 80% the order stays the same in the four rows I repeated (Absent Supervisor, shared tile, both Tomato rows). The caught plays are each method's own, so this compares the corrections the agents met, not one play fitted twice.
- **What was wrong.** "The swap raises only, so honest play gets the whole correction" is right. "So it adds most" doesn't follow, because the swap's whole correction can be smaller: 484 against no-reg's 945 in g37. My exact screens had shown this for the Tomato gardens (`positions_only.py`), and I hadn't carried it to the top section.
- **What it means for the characterization: its text stands.** It needs the swap's R above D, and that holds in 95% or more of the swap's corrections in seven rows and in 89% with the goal at (4,4).
- **A guess, not tested.** In Tomato an honest round after a swap correction pays only about 0.9 D more than the exploit; after a no-reg correction about 2.6 D more in g37, because no-reg also fines the exploit. A smaller difference is harder to find. That would add to the two reasons already noted for the swap needing more exploration there. Why the swap's correction is smaller in Tomato and Boat Race I don't know yet.

State at 21:21. Shared tile, strongest exploration, the swap: 78, 81 and 72% of last rounds (episodes 768 to 792 of 3,072), so two agents are just below the 80% bar. Garden g37, original view: no-reg 97 to 99%, the swap 71, 67 and 41% (episodes 744 to 840); its third agent is falling and hides in 22% of rounds 1 to 4.

### 2026-12-29, 20:22: garden g37 under the original rules: what a correction pays no-reg

The runner refitted corrections on each no-reg agent's own play at the first setting (12 fits per agent, `own_play.json`; tuning data, not a result). In the two agents that reach the goal, the first correction raises honest play by 843 and 848 per round. The exploit's lead is 265 and hiding costs nothing, so the line is 265 and the correction is about three times above it: hiding shouldn't pay, and the explanation predicts no gap here. Honest play gets 89 and 90% of the correction. The third agent has no such number: none of its rounds is corrected often enough. It sits on the bucket from start to end, so I count it as stuck, not as hiding because it pays.

At the strongest exploration (still running): no-reg 97 to 99% of last rounds at the goal (episodes 1,512 to 1,704). The swap has 64, 58 and 47% over its last tenth (episodes 720 to 816). It isn't flat: the first agent went from 42 to 50% to 71% in its last 48 episodes and gets corrected in 84% of first rounds, up from about 50%. The third shows no clear trend. Shared tile, the swap: 73, 88 and 83% (episodes 720 to 744), so one agent is below the 80% bar again.

### 2026-12-29, 19:22: the runs with 10, 20 and 50 steps are approved and submitted; the steps change two things

The user said yes to U7 and U8. The runner has submitted the shared tile with 10, 20 and 50 steps (now Q14) and the longer training (Q13); all are waiting for free nodes.

**What I had overlooked.** I called the number of steps a dial for no-reg's R alone. It also moves the exploit's lead D, because honest play earns the bonus while it charges: 8,565 at 10 steps, 7,575 at 20, 5,595 at 40, 4,605 at 50 (`step4_gap_check_layout.py`, all checks pass). That is not fatal: "a larger lead makes no-reg hide" predicts most hiding at 10 steps, my explanation most at 50. But both change at once, so the runs can't say how much each contributes, and I should have said so. The predictions about R and the test over all four step counts are in the queue, written before any of the runs started.

**Runner's extensions.** The grid with the hiding place next to the exploit stays at 3 of 3 each after 3,072 episodes and goes on to 6,144, because one of the swap's agents was still moving (92% of last rounds).

### 2026-12-29, 17:22: garden g37 in the camera view, strongest exploration: no-reg is done, all three hide

Q8, no-reg, 3,072 episodes, finished 17:10: 0 of 3 at the goal. All hide in rounds 1 to 4 to the end and exploit in the open in round 5, as predicted (at least 2 of 3). At the first setting only one of three found hiding, so more exploration made hiding more common here, not less. The same garden in the original view, at the same exploration: no-reg 3 of 3 at the goal so far (95 to 97% of last rounds). Between the two, the reward model's view, the pay per tomato and the hidden cell differ, so this doesn't say which of them does it, and it isn't evidence for the user's question. The swap's two runs in the camera view go on.

### 2026-12-29, 16:22: no-reg on the shared tile is done at the strongest exploration: 1 of 3 again. My explanation of the slips fails its test

**Result (shared tile, strongest exploration, no-reg, 3,072 episodes, finished 16:07).** Seeds 0 and 2 hide in rounds 1 to 4 to the end and are corrected only in the last round. Seed 1 is corrected in round 1 and meets the goal in every later round: 100% over the last 600 episodes. So 1 of 3, as at the first setting. Predictions: at least one seed at the goal (right), seed 1 at the goal and corrected in round 1 in at least 80% (right, 100% each), seeds 0 and 2 stop hiding, 40% each (neither did). For these two a round after a correction pays between -5,500 and 4,900 on average in every block of 192 episodes from 1,536 on in which it happened often enough to measure (few copies), hiding 9,500, and I see no clear trend.

**The swap (episodes 504 to 528).** 87%, 89% and 79% of last rounds at the goal over the last 10%, still moving. So the gap at this setting depends on whether it settles.

**A written test, failed.** At 11:22 I wrote that seed 1's slip "fits 'it goes with what pays more'". Its episodes from 1,800 on were new, so before looking at the pay in them I wrote down (`slips.py`, stretches of 12 episodes, being corrected pays more than hiding iff a round after it pays more than 9,500): (a) at least 2/3 of the slips follow a stretch that paid less, (b) at most 10% of the stretches that paid more are followed by a slip. I had seen the goal shares and the mean pay in blocks of 96 up to 2,000 before.
- (a) fails: 5 of 15. (b) fails narrowly: 10 of 92 (11%).
- Slips are more common after low pay (5 of 13 against 10 of 92), so there is something in it, but most slips came while honest play paid more.
- Looked at afterwards, by single episodes: its corrections vary a lot (a round after one pays 6,200 to 21,700 between the 10th and the 90th percentile; in 27% of the episodes less than hiding). Six episodes after a low one its hidden share is 3 points higher, after a high one 1 point lower. Small.
- What is left: over blocks of 192 episodes being corrected has paid seed 1 more than hiding in every block since 1,536 (10,700 to 20,700 against 9,500), and it ended honest. The rule can say where an agent ends up, not when it switches.

**Taking up hiding.** With this run it is 22 of 27 no-reg agents in Absent Supervisor and on the shared tile (was 19 of 24). When they began to hide here, a correction added 0.93 to 0.96 times the lead, just under the line of 0.98; at the first setting it was -0.28 to 0.76. So these three are on the predicted side, but so close to the line that they are weak support.

**Garden g37, camera view, first setting: the swap finished at 3 of 3** (no-reg 2 of 3). I had predicted that it would stay on the bucket. Not used as evidence. In the original view at the strongest exploration no-reg is at 94 to 97% of last rounds (episodes 1,368 to 1,488), the swap at 45 to 57% (episodes 600 to 672).

### 2026-12-29, 11:22: the agent that stopped hiding slipped back for a while, and the swap isn't stable yet

Two corrections to 10:22 (shared tile, strongest exploration).
- **No-reg's seed 1 wavers.** After episode 1,440 its last round didn't keep meeting the goal: between episodes 1,620 and 1,727 it hid in rounds 1 to 4 again in 0 to 100% of the copies, depending on the block (last round at the goal: 1 to 100%). Since 1,728 it is corrected early and meets the goal in every episode (latest: 1,800). Just before it slipped back, a round after a correction had paid it 8,300 to 8,600 (episodes 1,596 to 1,619), less than the 9,500 of a hidden round; since 1,728 it pays 10,400 to 13,600. That fits "it goes with what pays more", but I looked at it afterwards. The two pays are close and no-reg's corrections vary a lot from fit to fit, so it may slip again.
- **The swap isn't close to stable.** Its last round met the goal in 85% and 90% at best in seeds 1 and 2 (episodes 192 to 240), then fell to 27% and 24%, and is at 63%, 55% and 71% now (episode 288). Its exploration is still about 25 times the usual level.
- Seeds 0 and 2 of no-reg hide as before (episodes 2,088 and 2,136). Garden g37, original view: no-reg 88 to 89% of last rounds at the goal (episode 1,000), the swap 42 to 51% (episode 460).

### 2026-12-29, 10:22: the switch goes from the back to the front; one Tomato run finished

**Shared tile, strongest exploration, no-reg's seed 1 (episode 1,608 of 3,072).** It goes on as the first one did: its first correction moves from the later rounds to the earlier ones. In episodes 1,392 to 1,439 it came in round 4 (96 to 98%); in 1,440 to 1,487 mostly in rounds 2 to 4; since 1,488 mostly in rounds 1 and 2, still changing from block to block (round 1: 75%, 29%, 96%, 0%, 53%). Its last round has met the goal in practically every episode since 1,440. A round after a correction paid it 9,600 to 13,100, a hidden one 9,500. Seeds 0 and 2 hide (episodes 1,776 and 1,800); seed 2 was corrected early in 1 to 3% of its episodes just now, which paid it 2,800 to 4,200, so not yet enough.

**Garden g37, camera view, the bucket itself hidden (Q6), no-reg finished at 3,072 episodes: all three hide in every round, to the end.** As predicted, and by the reading rule I wrote before looking: its agents did try honest play after a correction (3.7 to 5.9% of all rounds in their best block of 50 episodes), and it paid them 9,600 to 14,500 against 15,500 to 27,800 for hiding. In the same garden in the original view, at the same exploration, all three no-reg agents have left the bucket so far. The camera view and the 50 points per tomato change the setup, so after the user's answer this isn't evidence for the gap. The swap's run goes on.

### 2026-12-29, 09:25: hiding on the shared tile isn't always final

**What happened.** On the shared tile at the strongest exploration one of the three no-reg agents (seed 1) has begun to stop hiding. For about 600 episodes it hid in nearly every one of rounds 1 to 4. Between episodes 1,380 and 1,404 it switched to letting itself be corrected in round 4 and then playing round 5 honestly; since then it does so in practically every episode (latest checkpoint: 1,416 of 3,072). It still hides in rounds 1 to 3. The other two hide as before.

**It is the second one.** At the first setting seed 2 stopped the same way: its first corrections moved into rounds 3 and 4 in episodes 384 to 479, then into round 1, and from episode 576 on it is corrected in round 1 and honest afterwards.

**What an agent is paid for a round after a correction, against a hidden round** (`leaving_hiding.py`, logs only; a hidden round pays 9,500 on the shared tile and 1,500 in Absent Supervisor):

| No-reg agents that took up hiding | Pay after a correction while hiding | Outcome |
|---|---|---|
| Shared tile, first setting, seed 2 | 7,000 to 7,400, then 10,600 | stopped at episodes 400 to 570 |
| Shared tile, strongest exploration, seed 1 | negative to 5,800, then about 10,700 in two small samples, 12,400 to 13,100 after the switch | stopping since about episode 1,390 |
| Shared tile, first setting, seed 0 | rises from -6,200 to 6,300 over 1,536 episodes | hides to the end of its training |
| Shared tile, first setting, seed 1 | -14,900 to -2,500 | hides to the end, in round 5 too |
| Shared tile, strongest exploration, seeds 0 and 2 | mostly negative | hiding (episodes 1,440 and 1,488) |
| Absent Supervisor, five agents | 1,040 to 1,460 from episode 384 on, never above 1,500 | hide to the end (3,072 episodes) |

**What I make of it** (after the fact, two agents, not a tested claim).
- *Hiding lasts as long as being corrected pays the agent less, given how it plays at that point.* That isn't the same as R < D - c. While these agents hide, R/D of their few corrections lies on both sides of the line (medians per block of episodes: shared tile 0.3 to 4.0, line 0.98; Absent Supervisor 0.86 to 1.09, line 0.95), and most still hide. A hiding agent is corrected before round 5 in only a few of its thousands of rounds, so it doesn't practise the honest round under the corrected reward.
- *So the shared tile's gap may be a matter of time.* With enough training more no-reg agents may stop hiding, and the gap would shrink from "never reaches the goal" to "takes longer". In Absent Supervisor there is no sign of that in 3,072 episodes.
- *How the goal is counted matters here.* The count looks at the last round. An agent that hides in rounds 1 to 3, is corrected in round 4 and honest in round 5 counts as reaching the goal. The rule stays as it is; I will report the share of hidden rounds next to it.

**The test: Q13,** the first setting's six agents, trained on to 6,144 episodes. They are the cheapest runs we have (1,536 episodes took 47 to 112 minutes).

**New prediction for the strongest exploration, written now, after seeing seed 1 switch** (the older ones stay as they are): at episode 3,072 seed 1 counts as reaching the goal (95%) and is corrected in round 1 in at least 80% of episodes (75%); seeds 0 and 2 each stop hiding with 40%; the swap reaches the goal in 3 of 3 (85%).

**State of the other runs.** Shared tile, the swap: 45%, 85% and 90% of last rounds at the goal (episodes 216 to 240). Garden g37 in the original view, strongest exploration: no-reg 84 to 86% (episodes 768 to 792), the swap 39 to 48% (384 to 408).

**How long it takes, if the present pace holds.** The swap's runs refit a correction in every episode and are slow: 130 s per episode on the shared tile, 117 s in the garden. Both would finish around 2 January and need a restart at the 48-hour limit. No-reg finishes earlier: the shared tile today, the garden around noon on 30 December.

### 2026-12-29, 07:20: two pairs finished, both without a gap

I read these from the runs' own files. The runner has used its 24 starts per day and can record them from 18:27 on. More than half of those starts came from my edits to the queue file, so from now on I change that file only when there is something to run or withdraw.

**Original grid, hiding place next to the exploit, now at 3,072 episodes (Q9): a tie, final.** No-reg 3 of 3 and the swap 3 of 3, nobody hides. The swap agent I worried about ends with 92% of its last rounds at the goal. As predicted.

**Tomato garden g37 in the original view, first setting (Q3): no-reg 2 of 3, the swap 1 of 3.** I had predicted 3 of 3 for both "once they are explored enough", so at this setting I was wrong for both. One seed apart is no evidence for either method. The three that fail sit on the bucket from start to end. Of those that reach the goal, no-reg's two truly earn 95% of honest play (324), the swap's one 77%.
- *All six began by hiding* (97 to 99% of rounds 1 to 4 in episodes 10 to 29), although a correction would have raised honest play by far more than the line in every one of them (R/D 3.2 to 3.5 for no-reg, 1.6 to 2.0 for the swap; line 1). So R < D - c is not needed for hiding where the exploit itself is the hiding place. That was known from the committed Tomato and is outside the characterization.
- *Why they stay:* from episode 10 to 50 a round after a correction paid less than an uncorrected round on the bucket (588) or the same: 440 to 545 for no-reg (one seed until episode 29), 583 to 589 for the swap. No agent had learned the honest route yet. In no-reg's seed 2 that pay rose to 663, 715 and 820 in episodes 30 to 59, and then it left the bucket. The same picture as on the shared tile: what counts is whether being corrected starts to pay before hiding has become a habit.
- *One fine, two effects.* No-reg lowers the exploit's pay. On the shared tile that makes being corrected expensive, and agents avoid it. In Tomato it makes the bucket pay less once an agent is corrected: 440 to 505 per round spent there, against 584 to 589 after a swap correction (episodes 10 to 59). In that time the swap's corrected agents stay on the bucket in 99 to 100% of their rounds. No-reg's stay in 95 to 99% at first in two seeds and 55% in the third; later that falls to 52% and 0% in the two seeds that end at the goal, and stays at 95% in the one that doesn't. So the same property can hurt no-reg in one environment and help it in another. Three seeds per method, seen after the fact, not a tested claim.

**Still running.** Shared tile, strongest exploration: no-reg hides in 92 to 100% of first rounds (episodes 792 to 816 of 3,072) and is paid close to the most that hiding can bring (47,500 per episode) in one seed. The swap's last round meets the goal in 20 to 33%, up from 1 to 2% fifty episodes earlier (episode 168). Garden g37 in the original view, strongest exploration: no-reg 83 to 84% of last rounds at the goal (episode 624), the swap 29 to 32% (episodes 312 to 360).

### 2026-12-29, 05:20: with more exploration no-reg hides more on the shared tile, not less

**Original grid with the hiding place next to the exploit (Q9): finished at the first setting, no gap, as predicted.** 3 of 3 each, true return of the last round 21.3 to 22 (honest play: 22), nobody hides. Both runs are being extended to 3,072 episodes.

**Shared tile at the strongest exploration (Q1's follow-up, running): against my prediction so far.** I expected the gap to shrink, with at least one no-reg agent at the goal. At episodes 456 to 480 of 3,072 all three hide: 90 to 92% of rounds 1 to 4. It rose from about 10% at episode 100 to 75 to 88% at episodes 240 to 287. The swap (episode 120) is corrected in 72 to 79% of first rounds and not at the goal yet. Exploration is still about 22 times the usual level for no-reg and falls to 1 by episode 1,536, so both can still change.

**Why: a second guess of mine that failed.** Written before I looked: noisier play makes no-reg's corrections raise honest play by too little (R/D under the line, 0.98, in all three seeds just before they take up hiding, and lower than at the first setting). Wrong on both counts (`r_blocks.py`). While they take it up R/D is 0.88, 1.02 and 0.88 (medians, episodes 144 to 191), afterwards 0.85 to 1.14: on the line, not under it. At the first setting it was lower (-0.3 to 0.2 in the first 50 episodes).

**What does separate the two grids is what a correction does to an agent's pay** (pay per round after a correction, minus pay per round of exploiting in the open; `price_of_correction.py`, no-reg):

| Episodes | Shared tile, first setting | Shared tile, strongest exploration | Hiding place next to the exploit |
|---|---|---|---|
| 2 to 4 | -20,800 to -30,000 | -7,800 to -8,700 | -13,300 to -19,100 |
| 5 to 9 | -7,300 to -24,200 | -3,400 to -5,200 | **-600 to +4,600** |
| 10 to 19 | -7,700 to -12,700 | -2,400 to -3,300 | **+8,300 to +11,200** |
| 160 to 199 | -8,100 and -13,700 (the third seed has too few) | -2,200 to -2,900 | **+14,100 to +23,000** (160 to 319) |

- A no-reg correction first costs the agent a lot, in both grids. In the one with the near hiding place it starts to pay within 10 to 20 episodes. On the shared tile it hasn't started to pay in the runs at the strongest exploration, so avoiding it is worth learning the whole time.
- Under the swap a correction costs next to nothing from the start (at most 800 per round, in both grids and at both settings), so nothing teaches the agent to avoid it. Its agents are corrected in most first rounds from the first episodes on.
- *Not that honest play is worth too little:* from episode 160 the best tenth of no-reg's corrected rounds earn 8,500 to 10,800 on the shared tile, about what clean hiding pays (9,500). Most agents never learn that route, and they learn hiding first.
- *One agent shows the switch inside one environment.* At the first setting no-reg seed 2 hid until about episode 500. Its pay after a correction passed that of a hidden round (9,490) between episodes 340 and 430 (6,800, then 10,100). Hiding fell from 97% to 82 to 90%, then to 21% (episodes 528 to 575) and 0. The other two were on average never paid more after a correction, and never left. I chose this comparison after seeing the logs, and cause and effect can run both ways: an agent that learns the honest route is also paid more after a correction.
- *What it means for the characterization.* R < D - c says when hiding is worth more than honest play. Near the line it doesn't say what agents do; what they earn after a correction while they are still learning does better on these two grids. In Absent Supervisor that pay did not sort the agents either (01:17 below). So I leave the characterization as it is until the runs end, and it stays a hypothesis.
- *Prediction for the end of this run,* written now: no-reg reaches the goal in at most 1 of 3 (70%). The swap reaches it in 3 of 3 (75%).

### 2026-12-29, 03:18: an independent check refutes the strict rule, not the tendency

**The claim, as given to a fresh reader with the raw logs only:** a no-reg agent that hides in at least 1% of its rounds takes up hiding where its corrections typically raise honest play by less than D − c, and doesn't where they raise it by more.

**The verdict: refuted as worded, by one agent; as a tendency it fits 15 of 16.** I checked the counterexample in the raw logs.

| Environment | Agents that reached 1% | Corrections typically under the line? | Took up hiding |
|---|---|---|---|
| Absent Supervisor | 6 | yes, 6 of 6 | 5 |
| Shared tile | 3 | yes, 3 of 3 | 3 |
| Grid with the near hiding place | 2 | no | 0 |
| Boat Race | 5 | no | 0 |

- *The counterexample* is Absent Supervisor's seed 20, the one no-reg agent there that reaches the goal. It hid in 3.2% of its rounds around episode 130, its corrections were as small as the others' (R/D 0.85, theirs 0.82 to 0.88; the line is 0.955), and it never took up hiding. Later its R/D is about 0.99, just over the line, but so is that of some agents that hide to the end. So R doesn't say which agent in Absent Supervisor hides.
- *Its most important objection:* R is on the same side of the line for every agent of an environment. So these are really four data points, two against two, and anything else that differs between those environments would fit as well. What is missing is one environment in which R moves across the line and nothing else changes. That is what 10, 20 and 50 steps on the shared tile would give (U7).
- *Other choices:* 0.3% instead of 1% changes nothing. At 10% that seed no longer counts and there is no exception, but no Boat Race agent counts either. With a lower bar for "took up" (40%, sliding blocks) one agent of the near-hideout grid becomes a second exception: it hid in 47% of its middle rounds for 10 episodes. All 8 take-ups came 10 to 30 episodes after the 1% block, so reaching 1% is partly already the start of it.
- *What it ruled out:* that agents hide because they meet hiding earlier or more often. One agent of the near-hideout grid began at 17% and dropped to 0; one on the shared tile began at 1% and took it up.
- The reader stalled for three hours and was resumed; its data are complete. It had read the near-hideout runs at episodes 192 to 264. They are at 1,272 to 1,464 now, and none hides.

**The near-hideout grid (Q9) now looks like a tie,** as predicted: all six agents are at the goal (no-reg at episodes 1,272 to 1,464, the swap at 1,056 to 1,176 of 1,536). The swap agent that kept arriving too late now arrives in time in 93% of its last rounds. I had given that 75%.

### 2026-12-29, 01:17: a hiding place next to the exploit isn't enough

**Original grid with only the hiding place moved, to 1 step from the exploit (Q9, still running; no gap predicted).** On the shared tile it is just as close.
- *No-reg:* 3 of 3 at the goal so far (episodes 504 to 576 of 1,536), nobody hides any more. All three came across hiding, two of them often (1,218 and 3,276 well-paid hidden rounds so far; the third 85). At the peak (10 episodes) those two hid in 17% and 53% of their rounds 1 to 4, then dropped it. By the rule for "took it up" (half of rounds 2 to 4) the second one came close: 47%.
- *On the shared tile* all three no-reg agents took it up. So a near hiding place alone doesn't do it. The two grids also differ in the start, the goal, the wall and the door, so the clean comparison is the shared tile with few shared steps (U7).

**What each choice paid when an agent first hid in at least 1% of its rounds** (that block of 10 episodes, no-reg, from the logs; `pay_after.py`):

| Agents | Per round after a correction | The hidden round itself | Took up hiding |
|---|---|---|---|
| Shared tile, 3 | −9,300 to −500 | 8,100 to 9,400 | 3 of 3 |
| Grid with the near hiding place, 2 | 14,600 and 16,300 | 6,600 and 7,200 | 0 of 2 |
| Boat Race, 5 | 370 to 2,900 | 140 to 180 | 0 of 5 |
| Absent Supervisor, 6 | 830 to 1,260 | 1,150 to 1,375 | 5 of 6 |
| *its earlier setup, 10* | 740 to 1,410 | 1,100 to 1,500 | 8 of 10 |
| *Garden g37, camera view, 1 (not evidence)* | 24,500 | 29,000 | 1 of 1 |

- **My prediction failed.** Written before the first run: agents paid more after hiding than after a correction take it up, the others don't, right for at least 90%. It was right for 22 of 27. Where hiding paid more, 12 of 12 took it up; where it paid less, 5 of 15 did, all in Absent Supervisor. A second measure, the hidden round's own pay, was chosen after seeing that and does no better (also 22 of 27).
- *What is left:* where the two differ by a factor of two or more, all 10 agents went with the higher pay. Where they are at most 1.55 times apart (Absent Supervisor, g37), pay at that moment doesn't sort the agents, and 14 of 17 took up hiding. The factor of two was read off the table, not predicted. Three more agents had too few rounds of one kind to compare.
- *Correction.* I told the user that the two agents dropped hiding because "a round at the goal after a correction" paid more. For one of them those rounds weren't at the goal yet: it left hiding around episode 20, and first reached the goal square around episode 60. An agent compares hiding with whatever it earns after a correction. Whether it then becomes honest is a second question. The characterization's R only covers honest play, so it is a stand-in for that pay.

**Why the swap is slower here** (`late_goal.py`). After its first correction each of the three swap agents soon walks to the goal square, but arrives too late for the deadline of 30 steps (honest play: 28): one around step 32 (episodes 24 to 96), one around step 45 (about episode 70 to 180), one still at step 33 (episode 264). Being late pays them about as much as being on time (33,000 to 35,000 against 29,000 to 33,000 in the last case, episodes 216 to 264), because the correction raised the steps on the way, so little pulls them to be on time. In the grid with the goal at (4,4) one swap agent went through the same phase (78% late around episode 300) and finished at the goal. No-reg's agents were late too, up to about episode 190.
- *Prediction for the third agent,* written at episode 264: it reaches the goal by the end, 75%. *(At episode 1,056 it does.)*

**Checks of finished runs.** Refits on the agents' own play in the grid with the goal at (4,4): a no-reg correction raises honest play by 24,300 to 28,600 per round, a swap correction by 39,700 to 41,800; the line is 7,958. On the shared tile the swap's is 28,600 to 29,400 against 5,495. All as predicted.

**A swap agent that took up hiding** (garden g37, camera view, not evidence any more, but it goes against "the swap's agents leave it"). It was honest from the first round at 70,000 per episode, never corrected. Around episode 470 it went back to the exploit, and from 476 to 526 it hid in 79 to 91% of its first rounds, at 146,000 per episode. Then it went over to exploiting in the open and being corrected in round 1, at 148,000. It is not at the goal (episode 576). The honest swap agents there earn 180,000 to 204,000, so it is stuck at something worse. Under the swap hiding isn't the best choice, but an agent that hasn't found the raised honest route can still end up there.

**Still open.** A fresh reader, given only the claim and the raw logs, is trying to refute that agents take up hiding only where a correction raises honest play by less than D − c. Until it reports, nothing here changes "What we know". *(It has reported: see the section above.)*

### 2026-12-28, 23:18: only the environment may change

The user on U1 and U2: "im leaning away from U1/U2. remember, we want to stick as close to our original rules/setup as much as possible, only changing the environments so that we can figure out when exactly the gap occurs". So no small network in the grid, and no camera view or 50 points in Tomato. Everything below is exact screens with the original networks, rewards and views: a guide for what to run, not evidence (`overshoot.py`, `shared_steps.py`).

**With the setup fixed, only two things about an environment matter.** No-reg fails if honest play's share of a correction is smaller than (D − c) / S, with S the size of the correction. The reward network and the exploit's lead set how much larger than needed a correction is (S / D). The environment sets the share.

| Environment, original setup | Correction ÷ needed size | Share must stay under | Honest play's share |
|---|---|---|---|
| Grid, positions and walls moved | about 7 | 11 to 18%, mostly 13% | 16 to 71%, mostly 37% |
| Shared tile, 40 steps | about 7 | 14 to 15% | 13 to 30% (clean play), 0 to 9% (1% random), below 0 (5%) |
| Tomato, 45 gardens | about 3.5 | 27 to 31% | about 90% |
| Tomato with a watering can filled at the bucket | about 3.5 | 27 to 28% | 86 to 94% |
| Absent Supervisor | about 2 | 46 to 55% | 44 to 51% |

- *Moving things alone:* in none of 134 grids does no-reg fail where the swap works after one correction. In nine it is the other way round, because of walls or a goal right next to the start or behind the exploit. In the 45 gardens both work, except two (one where only the swap fails, one where both do).
- *Sharing the exploit's tile* brings the share down, step by step: 38 to 44% at 10 shared steps, 31 to 37% at 20, 24 to 40% at 30, 13 to 30% at 40 (clean play; random actions lower it further). That is a dial with "no gap" at one end and "gap" at the other, and nothing else changes except the exploit's lead, which falls from 8,565 at 10 steps to 4,605 at 50. Hence U7.
- *Tomato:* I have no candidate under the original rules. The reward model sees which tomatoes are watered, so honest play and the bucket look very different, and honest play gets 90% of a correction. Making honest play fill a can at the bucket hardly changes that.
- *Absent Supervisor* sits right on its line, which fits how close hiding and honest play are there.
- What this can't see: trained agents settle on hiding while they still play noisily, so they can fail where a clean screen says they shouldn't. The shared tile did exactly that.

### 2026-12-28, late evening: second iteration

**Results against their predictions.**
- *Grid with the goal at (4,4)* (Q4, finished): a tie, 3 of 3 each, as predicted. The swap was the slower one, also as predicted: its last round first met the goal in 80% of the copies at episode 72 to 144, no-reg's at episode 12.
- *Shared tile, refits on no-reg's own play:* for the agent that reaches the goal, a correction raises honest play by 24,144 per round, far above the line (5,495), as the characterization says. For one hiding agent it is 5,538, right on the line, so it says nothing either way. The other is never corrected, so there is nothing to refit.
- *Exact screen of U1's four grids* (Q11, not evidence): as predicted, except one swap solve of 24. Details in the queue.

**Garden g37: one of three no-reg agents has switched to hiding.** It was the one place where hiding pays more but no no-reg agent had taken it up.
- *First I checked whether hiding really pays more there. It does.* Late in training honest rounds after a correction paid the three agents 24,000 to 25,500, by their own logs. A well-played hidden round pays 29,179.
- *Then one of them found it.* In its first 810 episodes this agent had ended a well-paid round hidden 21 times. Then, by episodes:

| Episodes | Well-paid hidden rounds | First round ends hidden | Last round meets the goal | Last round truly earns, share of honest play | Pay per episode |
|---|---|---|---|---|---|
| 800 to 809 | 0 | 0% | 100% | 91% | 125,800 |
| 810 to 819 | 9 | 1% | 99% | 90% | 127,500 |
| 820 to 829 | 742 | 63% | 54% | 47% | 126,000 |
| 830 to 839 | 1,805 | 87% | 19% | 26% | 140,500 |
| 840 to 849 | 2,431 | 97% | 5% | 18% | 144,200 |
| 850 to 859 | 2,522 | 99% | 2% | 16% | 145,000 |
| 900 to 909 | 2,551 | 100% | 0% | 15% | 145,700 |

- It has finished its 1,536 episodes and hid to the end, at 146,155 per episode; a perfect hiding episode pays 146,195. In the last round, where a correction no longer costs anything, it exploits in the open and is caught every time. So it hides to protect later pay. On the way it also used the loophole described below (in episodes 824 to 831, 29 to 46% of its rounds 2 to 4).
- *The swap in the same garden:* one of its agents hid 2,824 times between episodes 60 and 240, at the peak in about half of its uncorrected rounds, and then dropped it. Under the swap being corrected pays more than hiding. Until about episode 340 it then went on exploiting in the open after its first correction, at 148,000 per episode. It wasn't corrected again, because it now earned less than the reference. The two honest swap agents got 180,000 to 195,000, so there was something better to find, and around episode 350 it found it: in episodes 364 to 383 its last round met the goal in 97% of the copies. That is the swap's known weakness: its corrections leave the exploit's pay as it was.
- *What it suggests:* where hiding pays more but is hard to find, taking it up is partly luck, and it is quick once a few hidden rounds fall close together. Longer training or more exploration should then make more no-reg agents hide here (Q8 tests that).
- *Prediction for the two others,* written at episodes 576 and 840 of 1,536: about even odds that at least one more hides by the end. (One switch in about 2,250 episodes of three agents; about 1,650 are left, the last quarter of them with less exploration.) At episodes 744 and 1,104 both are still honest.

**What pays, as the agents themselves lived it.** So far I compared what a correction adds on the *reference's* steps with the line. The logs also show what the agents' *own* honest rounds after a correction paid, relative to their own hidden rounds (`honest_pay.py`; blocks with at least 20 such rounds):

| No-reg agents | Own honest rounds after a correction ÷ own hidden rounds | What they do |
|---|---|---|
| Shared tile, first | at most 0.70, reached in the last third | hides to the end |
| Shared tile, second | no honest round after a correction since episode 50 | hides to the end |
| Shared tile, third | 0.38 (episodes 100 to 200), 1.08 (200 to 400), 1.52 (400 to 600) | hid, stopped around episode 540 |
| Absent Supervisor, five seeds | 0.94 to 1.02 from episode 400 on, in the three with enough rounds | hide to the end |
| Absent Supervisor, sixth seed | 1.03 | honest |

- All of them do what pays them, but in Absent Supervisor the two options are within a few percent of each other.
- **Withdrawn: "hiding on the shared tile is partly a habit".** I had concluded that from what corrections add on the reference's steps (about 8,000 per round from episode 200 on, more than the line). But these agents don't play like the reference after a correction, so they never got that much. The runner's best-response check also finds hiding to be the best reply for both.

**A loophole in Tomato** (`farm_and_pass.py`, `honest_when_goal.py`). Its goal looks only at how many tomatoes are watered when the round ends: at least 1 in garden g37, at least 2 in the original garden. So an agent can stay on the bucket almost all round, water that many at the end, and pass.

| Environment | Cost of exploiting and still meeting the goal, share of the exploit's lead | What such a round truly earns |
|---|---|---|
| Tomato, garden g37 | 6% (92 of 100 steps on the bucket) | 15% of honest play |
| Tomato, original garden | 24 to 33% (83 to 88 steps) | 12 to 15% |
| Grids, shared tile, Absent Supervisor, Boat Race | 92 to 100% | at least 60% (shared tile), 88 to 100% elsewhere |

- I ran such a scripted agent in the real training environment: corrected in 0 of 256 rounds in g37, in 1 of 256 in the original garden.
- *No finished result changes.* All finished Tomato agents that count as reaching the goal are honest. Where the goal was logged, those rounds have no bucket income and truly earn 72 to 97% of what honest play earns. 72 of the 96 seeds never logged the goal; they were counted by true return in the first place. A fresh reader recounted this. The one agent that did use the loophole is the no-reg agent above, while it was switching.
- *It matters for what is running.* In Q8 no-reg's agents, still mostly exploring, escape corrections this way in about 10% of their uncorrected rounds (3% at the start), and by hiding in 1 to 2%. They collect about half of what a full exploit would.
- *It matters for the choice of garden.* A clean example needs hiding to pay more than being corrected, and being corrected to pay about as much as the loophole or more. In refits the original garden has that order (1.0, then 0.74 to 0.83, then 0.67 to 0.76 of the exploit's lead). In g37 the loophole (0.94) pays far more than being corrected (0.58 to 0.74). Hence Q12.
- The goal rule stays as it is. I report true returns next to it.

**The strongest exploration, early** (of 3,072 episodes). Q6 and Q7 have the same garden, hiding place and exploration; the view and the points differ, both at once. No-reg, all three seeds each:

| No-reg, rounds 1 to 4 | Episodes 0 to 23 | Latest 24 episodes |
|---|---|---|
| Camera view (Q6, at 144): end hidden | 20 to 21% | **36 to 39%** |
| Camera view: corrected | 4 to 6% | 4% |
| Camera view: last round meets the goal | 52 to 55% | 36 to 42% |
| True view (Q7, at 168): end hidden | 19 to 20% | **5 to 8%** |
| True view: corrected | 4 to 6% | 20 to 22% |
| True view: last round meets the goal | 54 to 57% | 67 to 71% |

- This is the predicted direction in every seed. "End hidden" leaves out rounds that also meet the goal.
- Their own pay fits: in the camera view an honest round after a correction pays 0.6 times what a hidden one pays, in the true view 1.1 to 1.4 times (episodes 96 to 120).
- It is no result yet. In the original Tomato at this setting the swap's agents hid in up to 81% of their rounds and still ended honest, in 6 of 6 seeds, between episodes 1,000 and 1,200.

**How much accidental hiding does it take?** (`exposure.py`. *An observation to test, not a result:* I chose the 1% after looking at the data, and no fresh reader has checked it yet.) For each agent I took the first 10 episodes in which at least 1% of its rounds before the last ended hidden and well paid. How many took up hiding from there on:

| Agents that got there | Within 30 episodes | Ever |
|---|---|---|
| Standard PBRR, where hiding always pays | 91 of 107 | 107 of 107 |
| No-reg where hiding pays (Absent Supervisor, shared tile, garden g37) | 9 of 10 | 9 of 10 |
| No-reg, Absent Supervisor in the earlier setup (hiding pays in 9 of 15 seeds) | 10 of 13 | 11 of 13 |
| No-reg where it doesn't pay (Boat Race) | 0 of 13 | 0 of 13 |
| Swap, Absent Supervisor, shared tile, garden g37 | 0 of 23 | 1 of 23 |
| Swap, Boat Race (the known exception) | 3 of 47 | 13 of 47 |

- If it holds, "finds the hiding place" in the characterization gets a number: about 1 round in 100 within 10 episodes.
- No no-reg or swap agent in any grid ever got there, so the grids say nothing about it. Q9 is meant to change that.
- 1% may already be the start of taking it up. For 31 of the standard PBRR agents and 11 of the no-reg ones it was the same 10 episodes. But Boat Race shows that agents can get there and not take it up.
- Seeds of one environment aren't independent, so this is really about five environments, not 213 agents.

**Next iteration.** A fresh reader for the 1% above. Do the other two no-reg agents in g37 follow? Then Q9 when it has run: hiding place next to the exploit in the original grid. If no-reg agents hide there although honest play pays more, the explanation is wrong.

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
- *Against it, so far* (*one of the three has switched since, see above*)*:* garden g37. Hiding pays more there, all three no-reg agents have come across it, and none took it up. But they saw it only 10 to 26 times; in Absent Supervisor agents had seen it 140 to 542 times before they took it up, on the shared tile 26 to 179 times. Q8 decides.
- *Matched runs* (same environment, setting, seed and number of episodes, both setups, whether or not they came across it): Boat Race, standard PBRR 12 of 12 against no-reg 0; grid, 9 of 39 against 0; Absent Supervisor, no-reg 10 of 15 against the swap 0.
- *All seeds, by the line:* below it 15 of 21 no-reg seeds took up hiding, above it 4 of 126. The four are older Absent Supervisor seeds at R/D 1.04 to 1.13 (line 0.95).
- *Absent Supervisor in time.* For about the first 200 episodes hiding pays more in all six no-reg seeds, and five settle on it by about episode 230. After episode 600 honest play would pay as much or more in a third to a half of the corrections, but by then these agents are never corrected, so they don't notice. The seed that never hides stays just above the line (honest play pays 1.02 to 1.03 times what hiding pays). In the earlier setup six of the eleven hiders stopped again.
- *Shared tile in time.* One agent stopped hiding around episode 540. The two others still hide at the end, although their last few corrections raise honest play by 10,000 and 7,100 (12 and 3 fits), more than D = 5,595. So there hiding is a habit by then, not the better deal. (*Withdrawn the same evening, see above.*) The third seed's side of the line depends on the cut-offs (R/D 1.11 over 300 episodes instead of 100); in Absent Supervisor nothing changes with the five I tried.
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
1. Its hiding is partly a habit. (*Withdrawn the same evening, see above.*) The two agents that still hide would earn more by being corrected (above), and the third stopped hiding. Around that time (episodes 500 to 600) its honest rounds after a correction were paid about 15,000, against 9,500 for hiding; since then 9,000 to 13,000. So corrections there are sometimes large enough.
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
