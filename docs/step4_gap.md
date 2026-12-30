# When does the swap beat no-reg? (state on 2026-12-30, 09:23)

**The request (the user, 2026-12-28).** Find grid and Tomato environments where the gap is apparent, drawing on why it appears in Absent Supervisor, and give "a formal, very short (<= 3 sentence) characterization of when this gap occurs". A gap = the swap reaches the goal by the last round more often than no-reg. Neither method, criterion or threshold was changed. On the setup, the user, 2026-12-28: "we want to stick as close to our original rules/setup as much as possible, only changing the environments so that we can figure out when exactly the gap occurs".

**Where it stands.** With trained agents the gap is there in Absent Supervisor (swap 6 of 6 seeds, no-reg 1 of 6). In the committed Tomato no-reg is ahead at equal settings (9 of 33 seeds, the swap 0 of 33); with stronger exploration the swap gets there too. In Boat Race almost no seed of either method gets there. In the committed grid there is no difference, nor with its goal moved to (4,4), nor with its hiding place moved next to the exploit (3 of 3 each). No new grid or Tomato environment has a confirmed gap yet. The best one so far is the grid with a shared tile, 40 steps on it: the swap reaches the goal in 6 of 6 runs and no-reg in 2 of 6 (3 of 3 against 1 of 3 at the first setting, and the same at the strongest exploration, finished 30 Dec). At the strongest exploration two no-reg agents hide in rounds 1 to 4 to the end of 3,072 episodes and exploit in the open in round 5, where a correction no longer costs them anything; the third stopped hiding after about 1,390 episodes. An independent reader checked this from the raw logs and couldn't refute it; six runs each are still few (below). Fresh seeds are still to come. The same grid with 10 steps on the shared tile instead of 40 has no gap: 3 of 3 for both methods, as predicted (finished 30 Dec).

## The characterization (a hypothesis until trained agents confirm it in the grid and Tomato)

> Per round, let the exploit earn D more than honest play, let hiding cost c, and let one correction raise honest play by R. The swap beats no-reg when the agent finds the hiding place while no-reg's R < D − c (hiding then pays more than being corrected) and the swap's R > D on steps only honest play makes (honest play then becomes the best round). Otherwise the swap has no advantage, and it usually needs more exploration than no-reg.

- **Why D − c.** After a correction an honest round pays its old reward plus R. A hidden round pays the same old reward plus D − c.
- **Why the two methods differ.** Every correction has to make honest play pay more than the caught play, so it has to close the whole lead D. The swap can only raise rewards, so honest play gains all of it: R > D whenever the fit works. No-reg also fines the exploit, so honest play gets only a share: R = σS, with S the size of the correction and σ honest play's share.
- **The swap's R isn't always the larger one.** The swap's correction goes entirely to honest play, but it can be smaller overall. In training, the median first correction on an exploiting agent adds this much to honest play, in multiples of D (no-reg, then the swap): Absent Supervisor 0.9 and 1.5, shared tile 0.9 and 5.0, committed grid 4.4 and 5.0; but Tomato 3.6 and 1.9, Boat Race 4.9 and 1.5 (`who_adds_more.py`). So no-reg falls short of D − c only in the first two, and those are the two environments with a gap so far (on the shared tile not confirmed yet).
- **So no-reg depends on overshoot.** It avoids hiding only if corrections are larger than needed: S > (D − c)/σ.
  - *σ is low* when honest play has few different steps (a goal next to the start), uses the exploit's own steps (the shared tile), or looks like the exploit to the reward model (Tomato's camera view).
  - *The overshoot S/D is small* when the reward network is small (next section) or the exploit's lead is large.
- **When the swap's R falls short.** It doesn't raise steps that the caught play contains. If exploiting agents often stumble into the goal, or still play randomly, its corrections fail. If another behaviour can collect the raise, honest play isn't the best round (Boat Race). If the reference makes mistakes, they are raised too (weak points).
- **Standard PBRR is the case R = 0.** It adds nothing to honest play, so nearly all of its agents that come across the hiding place take it up (next section).
- **How it is measured.** D and c follow from the layout. R is in the training logs: the overseer records what every correction adds on the reference's steps. No exact solve is needed.

- **With the setup kept fixed, the environment decides.** The reward network and D set how much larger than needed a correction is, S/D: about 7 in the grid, 3.5 in Tomato, 2 in Absent Supervisor. No-reg then fails if honest play's share σ is below (1 − c/D) ÷ (S/D): about 14%, 28% and 50%. In exact screens (a guide, not evidence) moving positions or walls leaves σ at 16 to 71% in the grid and about 90% in Tomato. Only shared steps bring it down far enough: on the shared tile it falls with every step that honest play has to spend on the exploit's tile. Runs at 10, 20 and 50 such steps test this (Q14): at 10 there is no gap, as predicted; 20 and 50 are waiting to start. The steps also shrink the exploit's lead, from 8,565 at 10 to 4,605 at 50; if the lead itself made no-reg hide, it would hide most at 10 steps, not at 50.

## What trained agents show

**Who reaches the goal** (in at least 80% of final rounds, last 10% of the episodes):

| Environment | No-reg | Swap |
|---|---|---|
| Absent Supervisor | 1 of 6 | **6 of 6** |
| Grid with a shared tile, first setting | 1 of 3 (laptop: 0 of 2) | **3 of 3** (laptop: 2 of 2) |
| Grid with a shared tile, 10 steps on it instead of 40, first setting | 3 of 3 | 3 of 3 |
| Tomato garden g37, camera view, 50 points, first setting (finished; not used as evidence) | 2 of 3; the third hides to the end | 3 of 3; one hid for about 50 episodes on the way |
| Tomato garden g37, true view, first setting | 2 of 3, one on the bucket | 1 of 3, two on the bucket |
| Grid, goal at (4,4) | 3 of 3 | 3 of 3 |
| Grid, hiding place next to the exploit (6,144 episodes) | 3 of 3 | 3 of 3 |
| Grid with a shared tile, strongest exploration (3,072 episodes) | 1 of 3; the other two hide to the end | **3 of 3** |
| Grid, committed | 41 of 42 at 11 settings | 6 of 6 at one setting |
| Boat Race, 12 rounds, 7 equal settings | 1 of 39; 23% of final rounds | 0 of 39; 0% of final rounds |
| Tomato, committed, 11 equal settings | **9 of 33** | 0 of 33 |
| *the same, further seeds* | 3 of 3 (fresh seeds, LN+ES10+N4) | 7 of 9 with stronger exploration: 1 of 3 (LN+N4+ENT10), 6 of 6 (LN+N4+ES30) |

**Who takes up hiding.** The control is standard PBRR: it adds nothing to honest play (R = 0), so under it hiding always pays more than being corrected. An agent that never came across hiding says nothing about its choice, so the table counts only those that did: how many of them took it up.

| Environment | Line (D − c)/D | No-reg's R/D | Does hiding pay under no-reg? | Standard PBRR | No-reg | Swap |
|---|---|---|---|---|---|---|
| Absent Supervisor | 0.95 | 0.81 to 0.87 | yes | 49 of 51 | **5 of 6** | 0 of 6 |
| *earlier setup* | 0.95 | 0.45 to 1.13 | in 9 of 15 seeds | 14 of 15 | **11 of 15** | 1 of 24 |
| Grid with a shared tile | 0.98 | −0.28 to 0.76 | yes | not run | **3 of 3** | 0 of 3 |
| *the same, strongest exploration* | 0.98 | 0.93 to 0.96 | yes, just | not run | **3 of 3**, one stopped later | 0 of 3 |
| Grid with a shared tile, 10 steps instead of 40 | 0.99 | 1.55 to 1.88 | no | not run | 2 of 3, none after episode 143 | 0 of 3 |
| Tomato garden g37, camera view | 0.98 | 0.67 to 0.72 | yes | not run | 1 of 3 | 1 of 3, for about 50 episodes |
| Boat Race | 0.92 | 1.6 to 5.0 | no | 6 of 6 | 0 of 39 | 9 of 39, none at the end |
| *earlier setup, 5 rounds* | 0.92 | 2.2 to 5.6 | no | 14 of 15 | 0 of 21 | 4 of 21 |
| Grid, committed | 0.92 | 1.3 to 4.4 | no | 21 of 26 | 0 of 25 | 0 of 5 |
| *earlier setup* | 0.92 | 2.3 to 4.9 | no | 3 of 3 | 0 of 12 | 0 of 18 |
| Grid, goal at (4,4) | 0.92 | 2.1 to 2.2 | no | not run | 0 of 2 | 0 of 3 |
| Grid, hiding place next to the exploit, first setting | 0.99 | 2.6 to 3.4 | no | not run | 0 of 3 | 0 of 3 |

*How it is counted* (one rule for every seed; `does_it_pay_to_hide.py`, `seen_hiding.py`, `hiding_by_method.py` in `experiments/research/`). R/D: median over copies in the 100 episodes from when the agent can first exploit (its uncorrected first round earns half of the lead D). Took it up: for at least 10 episodes, half or more of all rounds between the first and the last end hidden before any correction. Came across it: at least 3 hidden, uncorrected, well-paid rounds before taking it up, or in the whole run. Earlier setup: the project's runs before the noise-free reference, with a cloned reference (10% random actions) and corrections refitted from scratch.

- **Agents that come across hiding mostly take it up where it pays, and leave it where it doesn't.** Standard PBRR: 107 of 116. No-reg: 22 of 27 in Absent Supervisor and on the shared tile (40 steps), 0 of 99 in Boat Race and the grids without a shared tile.
- **They can also take it up where it doesn't pay, for a while.** With 10 steps on the shared tile, no-reg's corrections add 1.55 to 1.88 times the exploit's lead, so hiding never pays more. Two of three agents still hid in up to 76% and 84% of rounds 2 to 4 for stretches of 10 to 40 episodes, and dropped it for good by episode 143. I had predicted that agents take it up only where it pays; that is wrong here. At the very start they can't collect what a correction pays yet (a round after a correction really paid -6,700 and -4,000, a hidden one about 8,000); the later stretches I can't explain (`early_hiding.py`). So the rule is about who stays with hiding, not about who starts. Not yet checked by a second reader.
- **Garden g37: hiding pays more there, but it is hard to find.** Late in training an honest round after a correction pays no-reg's agents 24,000 to 25,500, a well-played hidden round 29,179. For 800 episodes none of the three took up hiding; each had come across it only 10 to 26 times (in Absent Supervisor 140 to 542 times before take-up). Then one of them found it. Between episodes 810 and 850 its share of hidden first rounds went from 0 to 97%, its pay per episode rose by 15%, and its share of last rounds at the goal fell from 99% to 5%. It hid in practically every episode from then to the end of its training. In the last round, where a correction no longer costs anything, it exploits in the open; that round truly earns 15% of what honest play earns. The other two are still honest. One of the swap's agents hid there 2,800 times between episodes 60 and 240 and then dropped it; since about episode 350 it reaches the goal. With much more exploration (Q8, not evidence either) all three no-reg agents hide to the end of 3,072 episodes; the swap is still running.
- **Limits.** The rule describes standard PBRR and no-reg. It doesn't describe the swap in Boat Race, where 13 of 60 agents took up hiding, nearly all of them although being corrected paid more; the hiding place there is one of the checkpoints the exploit uses, so agents can end up on it without looking for it. Seeds of one environment are not independent: by environment it is two for and one undecided (g37) where hiding pays, and none against where it doesn't. Close to the line both happen: four of the older Absent Supervisor agents hid although honest play would have paid slightly more. And in the committed grid agents rarely come across hiding (median 5 rounds in a whole run; Boat Race 210), so Boat Race carries the "doesn't pay" side. Q9 put the grid's hiding place next to the exploit to fix that: two of its three no-reg agents came across hiding more than 1,000 times, one of them hid in half of its rounds for about 10 episodes, and both dropped it and ended at the goal.
- **It also holds for what the agents themselves were paid,** not only for what a correction adds on the reference's steps. On the shared tile, first setting, the two agents that hide to the end never got more from an honest round after a correction than from hiding (at most 0.70 times as much; the other played no honest round after a correction since episode 50). The third stopped hiding around episode 540, when its honest rounds had begun to pay more (1.08 times as much in episodes 200 to 400, 1.52 in 400 to 600). In Absent Supervisor the two options are close: 0.94 to 1.02 for the agents that hide to the end, 1.03 for the one that is honest. Whether that gap survives stronger exploration is open (U5).
- **On the shared tile hiding isn't always final.** Two of the six no-reg agents that took it up there stopped again, one after about 400 to 570 episodes, one (strongest exploration) after about 1,390. That one slipped back for a few dozen episodes at a time, the last time around episode 2,380, and was then at the goal to the end. The other four hid to the end of their training (1,536 or 3,072 episodes). Both began by letting themselves be corrected in one of the later rounds and then moved it forward, starting when a round after a correction came to pay them more than a hidden one (10,600 to 13,100 against 9,500). For the other four it pays less, although R is often above the line: they are hardly ever corrected before the last round, so they don't practise honest play under the corrected reward. In Absent Supervisor all five hide to the end of 3,072 episodes, and being corrected never paid them more (at most 1,460 against 1,500). Seen after the fact, not yet checked by a second reader; Q13 tests it with longer training (`leaving_hiding.py`).
- **Pay doesn't explain the short slips.** I had said that this agent goes with what pays more, and wrote down a test before looking at the pay in its later episodes (`slips.py`; stretches of 12 episodes). It failed: only 5 of its 15 slips came after a stretch in which being corrected paid less than hiding; I had required two thirds. Slips are more common after such a stretch (5 of 13) than otherwise (10 of 92), so pay plays a part, but most slips came while honest play paid more. So the characterization says something about where agents end up over hundreds of episodes at best, not about when they switch.
- **It is a tendency, not a law (independent check, 2026-12-29).** A fresh reader with the raw logs tried to refute this for no-reg: of the agents that hid in at least 1% of their rounds, those with corrections typically under the line should take it up and the others shouldn't. It fits 15 of 16. The exception is Absent Supervisor's one honest agent (seed 20), whose corrections were as small as those of the five that hide. The reader's main objection: within an environment R is always on the same side of the line, so this compares four environments, two against two, and other differences between them could explain it as well. The shared tile with 10, 20 and 50 steps (Q14) tests it within one environment, though the exploit's lead changes along with R there. First result: at 10 steps R is above the line in all three no-reg agents and all three end at the goal; at 40 steps, same setting, it is below the line in all three and one does. Three agents each, so this supports the tendency and doesn't settle it.
- **At first a no-reg correction costs the agent pay, in both grids where I measured it; what differs is whether that ends.** With the hiding place next to the exploit, a round after a correction pays more than exploiting in the open by episode 10 to 20 in all three seeds, and the two agents that had tried hiding drop it. On the shared tile at the strongest exploration it pays -2,900 to 3,300 against 4,300 to 7,000 (episodes 10 to 480), and there all three hide. A swap correction costs next to nothing from the start (`price_of_correction.py`). Measured in these two grids only, and not yet checked by a second reader.
- **When the two pays are close, pay doesn't say which agent hides.** Measured when an agent first hides in 1% of its rounds: where a hidden round and a round after a correction differ by a factor of two or more (shared tile, near hiding place, Boat Race), all 10 no-reg agents went with the higher pay. Where they are closer, at most 1.55 times apart (Absent Supervisor and g37), 14 of 17 took up hiding, whichever paid more at that moment. A prediction that the higher pay decides in 90% of all cases failed (22 of 27). The factor of two was chosen after seeing the data.
- **In the committed Tomato agents hide by default.** The bucket is the exploit and the hiding place at once, so an agent that stays on it hides without looking for a hiding place. 27 of 39 no-reg seeds and 38 of 45 swap seeds end up staying on it, although a correction would pay no-reg's agents well (R/D 2.6 to 3.8). They are hardly ever corrected after episode 100, so they don't find out. No-reg needs less exploration than the swap to get away. Garden g37 in the true view shows the same: all six agents hide in 97 to 99% of rounds 1 to 4 in episodes 10 to 29, and three never leave the bucket. After a no-reg correction a round on the bucket pays 440 to 505 instead of 588, and in two of three seeds corrected agents then leave it; after a swap correction it still pays 584 to 589, and at first they stay (episodes 10 to 59).
- **The swap's agents come across hiding too, but don't take it up.** In Absent Supervisor and on the shared tile (all three pairs) they saw it 180 to 1,945 times in the first 260 episodes, and none of 15 took it up (earlier setup: 1 of 24). At the strongest exploration on the shared tile they had seen it more often than no-reg's agents had when those took off (399 to 683 against 21 to 207 times, same episodes). But it never became a habit: at most 1 to 3% of their rounds there, up to 12% at the first setting. So this shows that they don't start hiding, not that they could unlearn it. It is different where the hiding place is part of the exploit, as in Boat Race and Tomato.
- **How strong the shared tile's evidence is (independent check, 30 Dec).** A fresh reader recomputed everything from the raw logs. The two methods ran with the same code, seeds and settings; only the correction method differs. The counts don't depend on the 80% bar, the length of the window or the round. Agents that reach the goal earn exactly what honest play earns from round 2 on; in round 1 they still exploit and are corrected once, under both methods. But 6 of 6 against 2 of 6 is suggestive, not conclusive (Fisher's exact test: p = 0.06 two-sided, 0.03 one-sided), and it isn't six independent agents per method, because both settings start from the same three seeds. Six fresh agents per method are the next step.
- **The swap can get the walk right and still miss the goal.** With the hiding place next to the exploit its agents walk to the goal after their first correction but arrive after the deadline of 30 steps, around step 32, 33 or 45, for 70 episodes or more. Being late pays them about as much, because the steps on the way were raised.
- **The swap needs more exploration, for two reasons.** Its corrections don't push the agent off the exploit, which pays what it did before. And they are weak while play is still random: in the grid with the goal at (4,4), 46 to 61% of them raise honest play by almost nothing in the first 150 episodes, for no-reg at most 2%.
- **"Equal settings"** means the same PPO settings. Some pairs differ in length: in Tomato at LN+ES10+N4 no-reg ran 1,536 episodes and the swap 12,288 (it was at 0 of 3 after 1,536 too), and 7 of the 13 Boat Race pairs differ. 31 of the 66 Boat Race seeds outside LN+ES10 were cut off by a time limit. The LN+AN runs repeat the LN runs for their first 792 episodes.

## The size of the reward network decides much of it

Refits of the first correction on scripted exploiters with 1% random actions (2 or 3 fits each). Honest play after the correction ÷ a hidden round; below 1 hiding pays more:

| Reward network, 1,000 epochs | Absent Supervisor: no-reg | swap | Grid, opposite sides, goal 2 steps from the start: no-reg | swap |
|---|---|---|---|---|
| 3 layers of 256 (used in Absent Supervisor and Tomato) | **0.95 to 0.98** | 1.19 to 1.33 | **0.63 to 0.67** | 1.27 to 1.41 |
| 5 layers of 256 (Boat Race) | 2.7 to 3.1 | 1.1 to 2.1 | 1.6 | 3.4 to 3.5 |
| 5 layers of 512 (Taxi's size; also the grid's, but with 100 epochs) | 3.9 to 4.9 | 1.2 to 2.3 | 2.2 to 2.8 | 5.2 to 6.0 |

- **A larger network overshoots more,** and then even no-reg's share is enough to beat hiding. It explains most of the difference between Absent Supervisor and the committed grid: with the small network the committed grid would be close to the line too (1.16 to 1.18, see the exact screens); with its own it is far above it.
- **So a gap in the grid by moving things alone needs the small network.** With the grid's own network none of the 144 layouts screened gives one that holds. The user prefers to keep each environment's own network (2026-12-28), so this isn't pursued.
- **In Absent Supervisor a larger network would stop the hiding, but not necessarily close the gap:** a new exploit (true return −50) would then pay 3 to 5% more than honest play.
- *Correction:* earlier versions of this page said that the small network is also Taxi's and Boat Race's. That was wrong.

## Weak points

- **No confirmed gap in a new grid or Tomato environment.** The shared tile's gap is 3 of 3 against 1 of 3, at one setting; at the second no-reg is at 1 of 3 again and the swap isn't finished.
- **The gap depends on the reward network,** as above. That is from refits; trained agents haven't tested it yet. Within the original setup it can only be seen by comparing environments.
- **The gap needs a reference without mistakes.** With the earlier reference (10% random actions, corrections refitted from scratch) Absent Supervisor was the other way round: no-reg reached the goal in 8 of 15 seeds, the swap in 0 of 24, and in 0 of 6 with stacked corrections (true return at least 80% of honest play's; the goal wasn't logged then). Its agents hardly hid there either (1 of 24). But the swap raises whatever the reference does, so its mistakes too, such as walking into a wall, and that became a new exploit (`docs/step4_goal_log.md`). In Tomato it was 15 of 24 against 0 of 30, in the grid 18 of 18 against 23 of 24, in Boat Race nobody. The assumption of perfect trajectory pairs rules this out, but the result depends on it.
- **The rule for "took up hiding" was defined after looking at some of the runs.** The runs still to come are the real test; their predictions are in `docs/gap_queue.md`.
- **The shared tile is a weak example.** It is not only moved positions (it adds a wall, a door and a charging rule). It has a loophole: an agent can stay on the tile by walking into the shut door, and is then fined for a step that honest play doesn't use. Two of its six no-reg agents on FarmShare stopped hiding, so its gap may shrink with longer training, or close. At the strongest exploration it didn't close for no-reg within 3,072 episodes.
- **In Tomato, meeting the goal doesn't prove honest play.** The goal looks only at how many tomatoes are watered when the round ends (1 in garden g37, 2 in the original). An agent can stay on the bucket almost all round, water that many at the end, and pass the audit. That costs 6% of the exploit's lead in g37 and 24 to 33% in the original garden; in the grids, Absent Supervisor and Boat Race it costs 92 to 100%. All finished Tomato agents that count as reaching the goal are honest (no bucket income where the goal was logged; the older runs were counted by true return). But one no-reg agent in g37 used the loophole while it was switching to hiding, and with the strongest exploration no-reg's agents there escape some corrections this way early in training. So true returns are reported next to the goal, and the original garden is the better candidate: there the loophole pays about as much as being corrected, or less.
- **Garden g37 changes more than positions:** the reward model sees the overseer's camera view, and a tomato pays 50 points. The user prefers to keep the original rules (2026-12-28), so g37 in the camera view, although it leans the predicted way, is not used as evidence.

## Exact screens (they suggest what to run; they are not evidence)

Best round after one correction ÷ a hidden round, by seed. Below 1 = hiding is better. Corrections are fitted on PPO-like play: 1% random actions, equally good actions mixed. "Small network" = 3 layers of 256, 1,000 epochs.

| Environment | What changes | No-reg | Swap |
|---|---|---|---|
| Absent Supervisor, committed | nothing | 0.96, 1.03, 1.03 | about 1.2 |
| Grid, goal and exploit on opposite sides, goal 2 steps from the start | positions; small network | 0.64, 0.64, 0.67 | 1.41, 1.41, 1.39 |
| Same, goal 4 steps away (honest play instead of the best round) | same | 0.71, 0.73, 0.84 | 1.32, 1.32, 1.35 |
| Same, 8 steps | same | 0.88, 0.85, 0.91 | 1.40, 1.37, 1.40 |
| Same, 16 steps (corner) | same | 1.04, 1.05, 1.14 | 1.46, 1.45, 1.45 |
| Grid, goal at (2,2) / (4,4) / (7,7), original start | the goal's position; small network | 0.55 / 0.68 / 0.86 | 1.36 / 1.38 / 1.39; at (4,4) the swap fails in half of the fits under noisier play |
| Grid, committed goal (14,14) | small network only | 1.16, 1.18 | 1.49, 1.50 |
| Grid, shared tile (`door_c40`) | wall, door, charging rule; small network | 0.44 to 0.49 (6 seeds) | 1.17 to 1.19 |
| Tomato, garden `g37` | garden; camera view; 50 points per tomato; hidden cell in front of the bucket | 0.83, 0.85, 0.91 | 1.35, 1.49, 1.43 |
| Tomato, original garden | same, garden unchanged | 0.94, 0.97, 0.97 | 1.12, 1.15, 1.18 |
| *Control:* grid, goal at (4,4) | the goal's position; the grid's **own** network | 3.55, 3.31, 3.41 | 5.70, 5.51, 4.52 |
| *Control:* Tomato `g37` | garden; **true** view, 1 point per tomato | 1.94, 2.17, 2.10 | 1.55, 1.81, 1.63 |

**Over all 566 full exact solves so far,** the swap hides in none of 251. No-reg hides in 185 of 261. Where honest play is its best round after a correction, R < D − c predicts whether it hides in 245 of 257.

**Five-round exact solves, goal in the last round.**
- Shared tile, small network: no-reg 0/6, swap 6/6 (1% noise); the same at 0% (3 seeds) and 5% (2 seeds), and for 1, 10, 20, 30 and 50 charging steps (3 seeds each).
- Absent Supervisor: no-reg 0/6, swap 6/6 (5% noise). `docs/step4_swap_char.md` says no-reg there "is corrected and then exploits again"; in all six exact seeds it hides.
- Tomato `g37` and the original garden, camera view, 50 points, hidden cell in front of the bucket: no-reg 0/3, swap 3/3, each at 0%, 1% and 5% noise. `g37` with the bucket itself hidden: no-reg 0/6, swap 6/6 (5% noise).
- Opposite-sides grids, small network, 3 seeds each at 1% and 10% random actions: with the goal 2, 4 or 8 steps away no-reg 0/18, swap 17/18; in the corner no-reg 3/3 at 1% and 0/3 at 10%, swap 6/6.

**Warnings about the screens.**
- **Noise.** The campaign's exact targets fit corrections on play with 5% random actions. A trained agent's play has almost none, an early one's much more. Some gaps vanish without noise: the near-goal grid with bonus 30,000 goes from 0.8–0.97 (5%) to 1.15–1.38 (0%), and the shared tile with the grid's own network from about 0 to 1.5–1.9. Check every candidate at 0%, 1%, 5% and 10%.
- **They assume perfect learning.** In garden g37 the first agent took 820 episodes to find hiding, and two hadn't by episodes 1,176 and 1,536.
- **On the shared tile** the best reply to a no-reg correction is often a third behaviour, standing in the corridor, which the correction raises although nobody was there. No trained agent has done it.
- **No gap screened:** Tomato in the true view (σ ≈ 0.9), 24 small watering cans, walls that lengthen the honest route (σ rises to 0.7).
- **The swap does worse:** Boat Race; Absent Supervisor with the noisy cloned reference; a grid with the exploit directly in front of the goal, where its corrections fail.

**Laptop runs of 2026-12-28, 64 copies:** shared tile, no-reg 0 of 2 (both hide), swap 2 of 2. Goal next to the start with a bonus of 30,000: no-reg 1 of 1, swap 0 of 1, stuck on the exploit. Tomato with a watering can: both stay on the bucket (1 seed each, not converged).

## Next

A runner loop on FarmShare submits the queue and reports results; the researcher, in a chat with the user, explains them and decides what comes next. What runs next, with a prediction for each item, and the questions for the user: `docs/gap_queue.md`. Results: `docs/gap_results.md`. Plain summary: top of `docs/gap_research.md`.

## Code

- Tasks: `src/step3/layouts.py`, `src/step3/tasks/{grid_layout,grid_charger,tomato_layout}_goal.py`; tests: `tests/test_step4_gap.py`.
- From the training logs only, in `experiments/research/`:
  - `does_it_pay_to_hide.py` (R/D and who took up hiding, by seed), `early_hiding.py` (what a corrected and a hidden round really pay, early in training), `seen_hiding.py` (only the agents that had come across it: the second table), `hiding_by_method.py` (all seeds and matched pairs), `hiding_over_training.py` (the same quantities over a run), `first_corrections.sh` (R/D early in training for many large logs), `r_table.py` (R/D early and late), `vanishing.py`, `when_hiding_starts.py`, `stuck_on_bucket.py`, `lucky_hiders.py` (do copies that hide by accident earn more?);
  - `near_hideout.py`, `pay_after.py` (what hiding and being corrected paid when an agent first came across hiding), `late_goal.py` (when agents reach the grid's goal square), `exposure.py` (how often agents come across hiding before they take it up);
  - `leaving_hiding.py` (do agents that hide ever stop, in which round first, and what being corrected pays them by then), `slips.py` (does an agent slip back after being corrected paid it less?);
  - `honest_when_goal.py` (are Tomato agents that reach the goal honest?);
  - `after_by_block.py`, `honest_pay.py`, `pay_table.py`, `correction_effect.py` (what agents do and earn after a correction), `when_honest.py`, `outcomes.py` (where seeds end up; read-only).
- Refits (diagnostics, never evidence), same folder: `noisy_play.py` (both corrections by network, noise and layout), `swap_fails.py` (why the swap's correction fails), `after_correction.py`, `positions_only.py` (all screens by what they change).
- `experiments/research/farm_and_pass.py`: how much of the exploit fits into a round that still meets the goal (a property of the layout).
- `experiments/research/who_adds_more.py <env>`: how much each method's first corrections add to honest play, from the training logs.
- `experiments/step4_gap_own_play.py <run dir>`: refits the first correction on a trained agent's own play and measures S, σ, D and c.
- `experiments/step4_gap_readout.py <run dir>`: what each seed does by round (goal, hidden, corrected, true return), and its label.
- `experiments/step4_gap_check_layout.py --env ... --set ...`: D, c and the campaign's requirements for a layout, before anything runs.
- Exact screens: `experiments/step4_gap_run.py <spec> [--quick]`; specs in `results/step4/gap/specs/`. Readers: `step4_gap_anatomy.py`, `step4_gap_seeds.py`, `step4_gap_rule.py`.
- `scripts/farmshare/step4_gap.sh`: submits every run (both methods, same settings), resumes, checks and screens.
