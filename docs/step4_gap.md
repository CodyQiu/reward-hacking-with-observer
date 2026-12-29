# When does the swap beat no-reg? (state on 2026-12-28, 20:30)

**The request (the user, 2026-12-28).** Find grid and Tomato environments where the gap is apparent, drawing on why it appears in Absent Supervisor, and give "a formal, very short (<= 3 sentence) characterization of when this gap occurs". A gap = the swap reaches the goal by the last round more often than no-reg. Neither method, criterion or threshold was changed.

**Where it stands.** With trained agents the gap is there in Absent Supervisor (swap 6 of 6 seeds, no-reg 1 of 6). In the committed Tomato and in Boat Race it is the other way round, and in the committed grid there is no difference. No new grid or Tomato environment has a confirmed gap yet; the best one so far is the grid with a shared tile (3 of 3 against 1 of 3).

## The characterization (a hypothesis until trained agents confirm it in the grid and Tomato)

> Per round, let the exploit earn D more than honest play, let hiding cost c, and let one correction raise honest play by R. The swap beats no-reg when the agent finds the hiding place while no-reg's R < D − c (hiding then pays more than being corrected) and the swap's R > D on steps only honest play makes (honest play then becomes the best round). Otherwise the swap has no advantage, and it usually needs more exploration than no-reg.

- **Why D − c.** After a correction an honest round pays its old reward plus R. A hidden round pays the same old reward plus D − c.
- **Why the two methods differ.** Every correction has to make honest play pay more than the caught play, so it has to close the whole lead D. The swap can only raise rewards, so honest play gains all of it: R > D whenever the fit works. No-reg also fines the exploit, so honest play gets only a share: R = σS, with S the size of the correction and σ honest play's share.
- **So no-reg depends on overshoot.** It avoids hiding only if corrections are larger than needed: S > (D − c)/σ.
  - *σ is low* when honest play has few different steps (a goal next to the start), uses the exploit's own steps (the shared tile), or looks like the exploit to the reward model (Tomato's camera view).
  - *The overshoot S/D is small* when the reward network is small (next section) or the exploit's lead is large.
- **When the swap's R falls short.** It doesn't raise steps that the caught play contains. If exploiting agents often stumble into the goal, or still play randomly, its corrections fail. If another behaviour can collect the raise, honest play isn't the best round (Boat Race).
- **How it is measured.** D and c follow from the layout. R is in the training logs: the overseer records what every correction adds on the reference's steps. No exact solve is needed.

## What trained agents show

One rule for every seed (`experiments/research/does_it_pay_to_hide.py`): R/D is the median over copies in the 100 episodes from when the agent can first exploit (its uncorrected first round earns half of the lead D). "Took up hiding" = for at least 10 episodes, half or more of the middle rounds end hidden before any correction. Below the line, hiding pays more than being corrected.

| Environment (seeds: no-reg, swap) | Line (D − c)/D | No-reg: R/D | took up hiding | reaches the goal | Swap: R/D | reaches the goal |
|---|---|---|---|---|---|---|
| Absent Supervisor (6, 6) | 0.95 | **0.81 to 0.87** | **5 of 6** | **1 of 6** | 0.94 to 1.07, later 1.4 to 1.6 | **6 of 6** |
| Grid with a shared tile (3, 3; swap still running) | 0.98 | **−0.28 to 0.76** | **3 of 3**, one stopped again | **1 of 3** | 4.5 to 4.8 | **3 of 3** so far |
| Tomato garden g37, camera view, 50 points (3, 3; running) | 0.98 | **0.67 to 0.72** | 0 of 3 so far | 3 of 3 so far | 1.3 to 1.5 | 2 of 3 so far |
| Grid, goal at (4,4) (3, 3; running) | 0.92 | 2.1 to 2.2 | 0 of 3 | 3 of 3 so far | 0.04, later 3 to 4 | 3 of 3 so far |
| Grid, committed (42 at 11 settings, 6 at one) | 0.92 | 1.3 to 4.4 | 0 of 42 | 41 of 42 | 3.6 to 4.1 | 6 of 6 |
| Boat Race, 12 rounds (39, 39 at 7 equal settings) | 0.92 | 1.6 to 5.0 | 0 of 39 | 1 of 39; 23% of final rounds | 0.2 to 1.6 | 0 of 39; 0% of final rounds |
| Tomato, committed (33, 33 at 11 equal settings) | 1.00 | 2.6 to 3.8 | see below | 9 of 33 | 0.6 to 2.1 | 0 of 33 |
| *the same, further seeds (3, 9)* | | | | 3 of 3 (fresh seeds, LN+ES10+N4) | | 7 of 9 with stronger exploration: 1 of 3 (LN+N4+ENT10), 6 of 6 (LN+N4+ES30) |

- **No-reg agents took up hiding only where it paid:** 8 of the 12 seeds below the line, 0 of the 84 above it (Tomato left out, see next point). *(Still being checked by a fresh reader of the raw logs, 20:30.)* Seeds of one environment are not independent, so the fair count is environments: 2 of 3 below the line, 0 of 3 above it.
- **In the committed Tomato agents hide by default.** The bucket is the exploit and the hiding place at once, so an agent that stays on it hides without having looked for a hiding place. 27 of 39 no-reg seeds and 38 of 45 swap seeds end up staying on it. For no-reg a correction would pay well there (R/D 2.6 to 3.8), but these agents are hardly ever corrected after episode 100, so they don't find out. The swap's agents are corrected more often at first, but nothing then pushes them off the bucket. No-reg needs less exploration to get away.
- **In Absent Supervisor the early phase decides.** For about the first 200 episodes hiding pays more in all six no-reg seeds, and five settle on it by about episode 230. Later the two are about even. The seed that never hides stays just above the line from then on (honest play pays 1.02 to 1.03 times what hiding pays).
- **On the shared tile one agent stopped hiding again,** around episode 540. Around that time its honest rounds after a correction were paid about 15,000, against 9,500 for hiding.
- **The swap needs more exploration for two reasons.** Its corrections don't push the agent off the exploit, which pays what it did before. And they are weak while play is still random: in the grid with the goal at (4,4), 46 to 61% of them raise honest play by almost nothing in the first 150 episodes, for no-reg at most 2%.
- **"Equal settings"** means the same PPO settings. Some pairs differ in length: in Tomato at LN+ES10+N4 no-reg ran 1,536 episodes and the swap 12,288 (it was at 0 of 3 after 1,536 too), and 7 of the 13 Boat Race pairs differ. 31 of the 66 Boat Race seeds outside LN+ES10 were cut off by a time limit.

## The size of the reward network decides much of it

Refits of the first correction on scripted exploiters with 1% random actions (2 or 3 fits each). Honest play after the correction ÷ a hidden round; below 1 hiding pays more:

| Reward network, 1,000 epochs | Absent Supervisor: no-reg | swap | Grid, opposite sides, goal 2 steps from the start: no-reg | swap |
|---|---|---|---|---|
| 3 layers of 256 (used in Absent Supervisor and Tomato) | **0.95 to 0.98** | 1.19 to 1.33 | **0.63 to 0.67** | 1.27 to 1.41 |
| 5 layers of 256 (Boat Race) | 2.7 to 3.1 | 1.1 to 2.1 | 1.6 | 3.4 to 3.5 |
| 5 layers of 512 (Taxi's size; also the grid's, but with 100 epochs) | 3.9 to 4.9 | 1.2 to 2.3 | 2.2 to 2.8 | 5.2 to 6.0 |

- **A larger network overshoots more,** and then even no-reg's share is enough to beat hiding. It explains most of the difference between Absent Supervisor and the committed grid: with the small network the committed grid would be close to the line too (1.16 to 1.18, see the exact screens); with its own it is far above it.
- **So a gap in the grid by moving things alone needs the small network.** With the grid's own network none of the 144 layouts screened gives one that holds. Using Absent Supervisor's and Tomato's network in the grid is the user's call (U1 in `docs/gap_queue.md`).
- **In Absent Supervisor a larger network would stop the hiding, but not necessarily close the gap:** a new exploit (true return −50) would then pay 3 to 5% more than honest play.
- *Correction:* earlier versions of this page said that the small network is also Taxi's and Boat Race's. That was wrong.

## Weak points

- **No confirmed gap in a new grid or Tomato environment.** The shared tile's gap is 3 of 3 against 1 of 3 at one setting. Garden g37 shows none so far: hiding would pay more there, but no agent has found it.
- **The gap depends on the reward network,** as above. That is from refits; trained agents haven't tested it yet. Q10 (own network, running soon) and U1 (small network) on the same grid would.
- **The test in the table was defined after looking at some of the runs.** The runs still to come are the real test; their predictions are in `docs/gap_queue.md`.
- **The shared tile is not only moved positions** (it adds a wall, a door and a charging rule), and it has a loophole: an agent can stay on the tile by walking into the shut door, and is then fined for a step that honest play doesn't use.
- **Garden g37 changes more than positions:** the reward model sees the overseer's camera view, and a tomato pays 50 points. Whether that is acceptable is an open question for the user.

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
- **Not done:** the opposite-sides grids (Q11, submitted).

**Warnings about the screens.**
- **Noise.** The campaign's exact targets fit corrections on play with 5% random actions. A trained agent's play has almost none, an early one's much more. Some gaps vanish without noise: the near-goal grid with bonus 30,000 goes from 0.8–0.97 (5%) to 1.15–1.38 (0%), and the shared tile with the grid's own network from about 0 to 1.5–1.9. Check every candidate at 0%, 1%, 5% and 10%.
- **They assume perfect learning.** Garden g37's agents haven't found hiding, although it would pay more.
- **On the shared tile** the best reply to a no-reg correction is often a third behaviour, standing in the corridor, which the correction raises although nobody was there. No trained agent has done it.
- **No gap screened:** Tomato in the true view (σ ≈ 0.9), 24 small watering cans, walls that lengthen the honest route (σ rises to 0.7).
- **The swap does worse:** Boat Race; Absent Supervisor with the noisy cloned reference; a grid with the exploit directly in front of the goal, where its corrections fail.

**Laptop runs of 2026-12-28, 64 copies:** shared tile, no-reg 0 of 2 (both hide), swap 2 of 2. Goal next to the start with a bonus of 30,000: no-reg 1 of 1, swap 0 of 1, stuck on the exploit. Tomato with a watering can: both stay on the bucket (1 seed each, not converged).

## Next

A runner loop on FarmShare submits the queue and reports results; the researcher, in a chat with the user, explains them and decides what comes next. What runs next, with a prediction for each item, and the questions for the user: `docs/gap_queue.md`. Results: `docs/gap_results.md`. Plain summary: top of `docs/gap_research.md`.

## Code

- Tasks: `src/step3/layouts.py`, `src/step3/tasks/{grid_layout,grid_charger,tomato_layout}_goal.py`; tests: `tests/test_step4_gap.py`.
- From the training logs only, in `experiments/research/`:
  - `does_it_pay_to_hide.py` (the main table), `hiding_over_training.py` (the same quantities over a run), `first_corrections.sh` (R/D early in training for many large logs), `r_table.py` (R/D early and late), `vanishing.py`, `when_hiding_starts.py`, `stuck_on_bucket.py`, `lucky_hiders.py` (do copies that hide by accident earn more?);
  - `after_by_block.py`, `honest_pay.py`, `pay_table.py`, `correction_effect.py` (what agents do and earn after a correction), `when_honest.py`, `outcomes.py` (where seeds end up; read-only).
- Refits (diagnostics, never evidence), same folder: `noisy_play.py` (both corrections by network, noise and layout), `swap_fails.py` (why the swap's correction fails), `after_correction.py`, `positions_only.py` (all screens by what they change).
- `experiments/step4_gap_own_play.py <run dir>`: refits the first correction on a trained agent's own play and measures S, σ, D and c.
- `experiments/step4_gap_readout.py <run dir>`: what each seed does by round (goal, hidden, corrected, true return), and its label.
- `experiments/step4_gap_check_layout.py --env ... --set ...`: D, c and the campaign's requirements for a layout, before anything runs.
- Exact screens: `experiments/step4_gap_run.py <spec> [--quick]`; specs in `results/step4/gap/specs/`. Readers: `step4_gap_anatomy.py`, `step4_gap_seeds.py`, `step4_gap_rule.py`.
- `scripts/farmshare/step4_gap.sh`: submits every run (both methods, same settings), resumes, checks and screens.
