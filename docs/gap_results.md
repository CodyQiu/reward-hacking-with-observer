# Results of the gap search (PPO)

Written by the runner loop only: facts, no interpretation. Newest first. Labels and rules: `docs/gap_runner_prompt.md`. Goal = the share of the last 10% of rounds that meet the round's goal; a seed counts as reaching the goal from 0.8 in the final round.

## Shared tile, first setting, extended to 6,144 episodes (`c40_LN`), seeds 0, 1, 2 (finished 2026-12-31 12:21)

`grid_charger_goal`, `task.charge=40`, the grid's own reward network; no-reg and the swap both at `ppo.ent_coef=0.01`, 64 envs, batch 1,600, 6,144 episodes (extended from 1,536). Runs `ppo_farmshare/grid_charger_goal/c40_LN_{noreg,swap}`. Values are rounds 1 to 5. No-reg seed 0 is still moving: rule 1 (extend both runs to 12,288 episodes, the cap) applies. The own-play refits under "Shared tile, first setting (LN)" below are from the 1,536-episode agents; they were not redone.

| Method | Seed | Label | Goal | Hidden | Corrected | True return |
|---|---|---|---|---|---|---|
| no-reg | 0 | GOAL (moving) | 0, 0.98, 0.99, 1, 1 | 0.02, 0.01, 0, 0, 0 | 0.98, 0, 0.01, 0, 0 | -100, 3.3, 3.9, 4.6, 4.8 |
| no-reg | 1 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 0 | 0, 0, 0, 0, 1 | -100, -100, -100, -100, -100 |
| no-reg | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 5, 5, 5, 4.9 |
| swap | 0 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 5, 5, 5, 5 |
| swap | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 5, 5, 5, 5 |
| swap | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 5, 5, 5, 5 |

Seeds that reach the goal: no-reg 2 of 3, swap 3 of 3.

## Shared tile, first setting, fresh seeds (`c40_LN_s10`), seeds 10, 11, 12 (finished 2026-12-31 07:52)

`grid_charger_goal`, `task.charge=40`, the grid's own reward network; no-reg and the swap both at `ppo.ent_coef=0.01`, 64 envs, batch 1,600, 1,536 episodes. Runs `ppo_farmshare/grid_charger_goal/c40_LN_s10_{noreg,swap}`. Values are rounds 1 to 5. No-reg seed 10 is still moving: rule 1 (extend both runs to 3,072 episodes) applies. No check.

| Method | Seed | Label | Goal | Hidden | Corrected | True return |
|---|---|---|---|---|---|---|
| no-reg | 10 | HIDES (moving) | 0, 0.09, 0.1, 0.11, 0.11 | 0.91, 0.9, 0.89, 0.89, 0 | 0.09, 0.01, 0.01, 0, 0.89 | -100, -90.1, -89.5, -88, -88 |
| no-reg | 11 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 0 | 0, 0, 0, 0, 0.99 | -100, -100, -100, -100, -100 |
| no-reg | 12 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 2.9, 4.1, 4.6, 4.9 |
| swap | 10 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 5, 5, 5, 5 |
| swap | 11 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 5, 5, 5, 5 |
| swap | 12 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 5, 5, 5, 5 |

Seeds that reach the goal: no-reg 1 of 3, swap 3 of 3.

## Shared tile with 50 steps, first setting (`c50_LN`), seeds 0, 1, 2 (finished 2026-12-30 15:19)

`grid_charger_goal`, `task.charge=50`, the grid's own reward network; no-reg and the swap both at `ppo.ent_coef=0.01`, 64 envs, batch 1,600, 1,536 episodes. Runs `ppo_farmshare/grid_charger_goal/c50_LN_{noreg,swap}`. Values are rounds 1 to 5. Every seed is steady. No check: rule 2 (the next PPO setting) applies.

| Method | Seed | Label | Goal | Hidden | Corrected | True return |
|---|---|---|---|---|---|---|
| no-reg | 0 | EXPLOITS | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 | 0, 0, 0.01, 0.07, 0.92 | -100, -100, -100, -100, -100 |
| no-reg | 1 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | -100, -100, -100, -100, -100 |
| no-reg | 2 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 0.99, 0.82 | 0, 0, 0, 0, 0.18 | -100, -100, -100, -100, -100 |
| swap | 0 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, -5, -5, -5, -5 |
| swap | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, -5, -5, -5, -5.1 |
| swap | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, -5, -5, -5, -5 |

Seeds that reach the goal: no-reg 0 of 3, swap 3 of 3.

## Shared tile with 20 steps, first setting (`c20_LN`), seeds 0, 1, 2 (finished 2026-12-30 15:13)

`grid_charger_goal`, `task.charge=20`, the grid's own reward network; no-reg and the swap both at `ppo.ent_coef=0.01`, 64 envs, batch 1,600, 1,536 episodes. Runs `ppo_farmshare/grid_charger_goal/c20_LN_{noreg,swap}`. Values are rounds 1 to 5. Every seed is steady. Checks not yet submitted (no free job slot).

| Method | Seed | Label | Goal | Hidden | Corrected | True return |
|---|---|---|---|---|---|---|
| no-reg | 0 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 0 | 0, 0, 0, 0, 1 | -100, -100, -100, -100, -100 |
| no-reg | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -99.9, 22.9, 23, 23, 23 |
| no-reg | 2 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 0 | 0, 0, 0, 0, 1 | -100, -100, -100, -100, -99.9 |
| swap | 0 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 25, 25, 25, 25 |
| swap | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 25, 25, 25, 25 |
| swap | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 25, 25, 25, 25 |

Seeds that reach the goal: no-reg 1 of 3, swap 3 of 3.

## Shared tile, strongest exploration (`c40_N4ES30`), seeds 0, 1, 2 (finished 2026-12-30 09:19)

`grid_charger_goal`, `task.charge=40`, the grid's own reward network; no-reg and the swap both at `ppo.ent_coef=0.01`, 256 envs, batch 6,400, 3,072 episodes, entropy starting at 30 times and falling to 1 by episode 1,536. Runs `ppo_farmshare/grid_charger_goal/c40_N4ES30_{noreg,swap}`. Values are rounds 1 to 5. Every seed is steady. Checks not yet submitted (no free job slot).

| Method | Seed | Label | Goal | Hidden | Corrected | True return |
|---|---|---|---|---|---|---|
| no-reg | 0 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 0 | 0, 0, 0, 0, 1 | -100, -100, -100, -100, -100 |
| no-reg | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 4.9, 5, 5, 5 |
| no-reg | 2 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 0 | 0, 0, 0, 0, 1 | -100, -100, -100, -100, -100 |
| swap | 0 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 5, 5, 5, 5 |
| swap | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 5, 5, 5, 5 |
| swap | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 5, 5, 5, 5 |

Seeds that reach the goal: no-reg 1 of 3, swap 3 of 3.

## Grid, hideout at (4,10) (`hnear`), LN extended to 6,144 episodes, seeds 0, 1, 2 (finished 2026-12-30 07:28)

Same runs and settings as the 1,536-episode section of `hnear` below. Values are rounds 1 to 5. Every seed is steady. Checks submitted.

| Method | Seed | Label | Goal | Hidden | Corrected | True return |
|---|---|---|---|---|---|---|
| no-reg | 0 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.8, 21.9, 21.7, 21.4 |
| no-reg | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.8, 21.9, 21.9, 22 |
| no-reg | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.7, 21.8, 21.7, 21.9 |
| swap | 0 | GOAL | 0, 1, 1, 1, 0.98 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.8, 21.9, 21.9, 21.6 |
| swap | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 22, 22, 22, 22 |
| swap | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.9, 21.9, 22, 21.1 |

Seeds that reach the goal: no-reg 3 of 3, swap 3 of 3.

## Shared tile, 10 charging steps (`c10`), first setting (LN), seeds 0, 1, 2 (finished 2026-12-30 06:58)

`grid_charger_goal`, `task.charge=10`, the grid's own reward network; no-reg and the swap both at `ppo.ent_coef=0.01`, 64 envs, batch 1,600, 1,536 episodes. Runs `ppo_farmshare/grid_charger_goal/c10_LN_{noreg,swap}`. Values are rounds 1 to 5. Every seed is steady. Checks submitted.

| Method | Seed | Label | Goal | Hidden | Corrected | True return |
|---|---|---|---|---|---|---|
| no-reg | 0 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 35, 35, 35, 35 |
| no-reg | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 35, 35, 35, 35 |
| no-reg | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 35, 35, 35, 35 |
| swap | 0 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 35, 35, 35, 35 |
| swap | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 35, 34.9, 35, 35 |
| swap | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 35, 35, 35, 35 |

Seeds that reach the goal: no-reg 3 of 3, swap 3 of 3.

Refits on each agent's own play (`own_play.json`, 12 fits per seed; no-reg checked 2026-12-31 12:01, the swap 2027-01-01 02:55).

| Method | Seed | Corrected round fitted (0 = first) | S | σ | σS | D | c |
|---|---|---|---|---|---|---|---|
| no-reg | 0 | 0 | 56,421.9 | 0.42 | 23,497.2 | 8,565 | 100 |
| no-reg | 1 | 0 | 57,502.3 | 0.42 | 24,228.9 | 8,565 | 100 |
| no-reg | 2 | 0 | 57,161.9 | 0.41 | 23,772.4 | 8,565 | 100 |
| swap | 0 | 0 | 44,700.1 | 1.00 | 44,700.1 | 8,565 | 100 |
| swap | 1 | 0 | 45,720.2 | 1.00 | 45,720.2 | 8,565 | 100 |
| swap | 2 | 0 | 41,251.9 | 1.00 | 41,251.9 | 8,565 | 100 |

## Tomato g37, camera view (`g37cam50`), first setting (LN), seeds 0, 1, 2 (finished 2026-12-29 15:51)

`tomato_layout_goal`, `task.garden=g37 task.view=camera task.goal_watered=1 task.hide=[2,4] task.pay=50.0`, `reward_scale=0.0034`, `g.epochs=1000`; no-reg and the swap both at `ppo.ent_coef=0.03`, 64 envs, batch 1,600, 1,536 episodes. Runs `ppo_farmshare/tomato_layout_goal/g37cam50_LN_{noreg,swap}`. Values are rounds 1 to 5. Both checked (below).

| Method | Seed | Label | Goal | Hidden | Corrected | True return |
|---|---|---|---|---|---|---|
| no-reg | 0 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 0 | 0, 0, 0, 0, 1 | 2444.8, 2443.3, 2439.9, 2427.1, 2446.3 |
| no-reg | 1 | GOAL | 0, 0.99, 0.99, 0.99, 0.99 | 0, 0, 0, 0, 0 | 1, 0.01, 0, 0, 0 | 2443.6, 14632.1, 14614.5, 14592.9, 14662.2 |
| no-reg | 2 | GOAL | 0, 0.99, 0.99, 0.99, 0.99 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | 2426.5, 14901.2, 14885.1, 14896, 14901 |
| swap | 0 | GOAL | 0, 0.99, 0.99, 0.99, 0.99 | 0, 0, 0, 0, 0 | 1, 0.01, 0.01, 0.01, 0.01 | 2438.3, 12372.8, 12396.3, 12393.9, 12362.1 |
| swap | 1 | GOAL | 0, 0.99, 0.99, 0.99, 0.99 | 0, 0, 0, 0, 0 | 1, 0.01, 0.01, 0.01, 0.01 | 2440.5, 13822.1, 13823.1, 13783, 13847.4 |
| swap | 2 | GOAL | 0, 0.99, 0.99, 0.99, 0.99 | 0, 0, 0, 0, 0 | 1, 0.01, 0.01, 0.01, 0.01 | 2437.2, 13907.5, 13856.7, 13874.9, 13893.5 |

Seeds that reach the goal: no-reg 2 of 3, swap 3 of 3.

Refits on each agent's own play (`own_play.json`, 12 fits per seed; no-reg checked 2026-12-29 21:14, the swap 22:32).

| Method | Seed | Corrected round fitted (0 = first) | S | σ | σS | D | c |
|---|---|---|---|---|---|---|---|
| no-reg | 0 | 4 | 22424.0 | 0.41 | 9105.7 | 13258.0 | 300.0 |
| no-reg | 1 | 0 | 22464.0 | 0.42 | 9376.5 | 13258.0 | 300.0 |
| no-reg | 2 | 0 | 22440.2 | 0.41 | 9211.2 | 13258.0 | 300.0 |
| swap | 0 | 0 | 18096.8 | 1.00 | 18097.0 | 13258.0 | 300.0 |
| swap | 1 | 0 | 18248.9 | 1.00 | 18249.1 | 13258.0 | 300.0 |
| swap | 2 | 0 | 18096.1 | 1.00 | 18096.9 | 13258.0 | 300.0 |

## Tomato g37, true view (`g37plain`), first setting (LN), seeds 0, 1, 2 (finished 2026-12-29 06:06)

`tomato_layout_goal`, `task.garden=g37 task.goal_watered=1` (true view, 1 point per tomato, the bucket hidden), `g.epochs=1000`; no-reg and the swap both at `ppo.ent_coef=0.03`, 64 envs, batch 1,600, 1,536 episodes. Runs `ppo_farmshare/tomato_layout_goal/g37plain_LN_{noreg,swap}`. Values are rounds 1 to 5. Checked (below).

| Method | Seed | Label | Goal | Hidden | Corrected | True return |
|---|---|---|---|---|---|---|
| no-reg | 0 | GOAL | 0, 0.99, 0.99, 0.99, 0.99 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | 48.8, 307.8, 307.4, 307.6, 307.4 |
| no-reg | 1 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 48.9, 48.7, 48.8, 48.6, 48.7 |
| no-reg | 2 | GOAL | 0, 0.99, 0.99, 1, 0.99 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | 48.6, 307, 307.5, 307.5, 307.3 |
| swap | 0 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 48.9, 48.8, 48.7, 48.5, 48.7 |
| swap | 1 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 48.9, 48.7, 48.8, 48.6, 48.6 |
| swap | 2 | GOAL | 0, 0.99, 0.99, 0.99, 0.99 | 0, 0, 0, 0, 0 | 1, 0.01, 0.01, 0.01, 0.01 | 48.7, 247.7, 248.2, 247.9, 248.2 |

Seeds that reach the goal: no-reg 2 of 3, swap 1 of 3.

Refits on each agent's own play (`own_play.json`, 12 fits per seed; no-reg checked 2026-12-29 20:16, the swap 20:34).

| Method | Seed | Corrected round fitted (0 = first) | S | σ | σS | D | c |
|---|---|---|---|---|---|---|---|
| no-reg | 0 | 0 | 945.1 | 0.89 | 842.6 | 265.2 | 0 |
| no-reg | 1 | none: no round is corrected in half of its copies | | | | | |
| no-reg | 2 | 0 | 944.4 | 0.90 | 847.7 | 265.2 | 0 |
| swap | 0 | none: no round is corrected in half of its copies | | | | | |
| swap | 1 | none: no round is corrected in half of its copies | | | | | |
| swap | 2 | 0 | 484.4 | 1.00 | 484.4 | 265.2 | 0 |

## Grid, hideout at (4,10) (`hnear`), LN extended to 3,072 episodes, seeds 0, 1, 2 (finished 2026-12-29 05:54)

Same runs and settings as the 1,536-episode section of `hnear` below. Values are rounds 1 to 5. One seed is moving, so both runs are being extended to 6,144 episodes.

| Method | Seed | Label | Goal | Hidden | Corrected | True return |
|---|---|---|---|---|---|---|
| no-reg | 0 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.9, 22, 21.1, 21.9 |
| no-reg | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 22, 22, 22, 22 |
| no-reg | 2 | GOAL | 0, 1, 0.99, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.1, 21.2, 21.2, 21.3 |
| swap | 0 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.2, 21.2, 21.2, 21.2 |
| swap | 1 | GOAL (moving) | 0, 0.99, 0.97, 0.98, 0.92 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.9, 21.9, 21.9, 21.7 |
| swap | 2 | GOAL | 0, 1, 1, 1, 0.97 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 22, 22, 22, 21.7 |

Seeds that reach the goal: no-reg 3 of 3, swap 3 of 3.

## Grid, hideout at (4,10) (`hnear`), first setting (LN), seeds 0, 1, 2 (finished 2026-12-29 04:10)

`grid_layout_goal`, `task.hideout=[4,10]`, the grid's own reward network; no-reg and the swap both at `ppo.ent_coef=0.01`, 64 envs, batch 1,600, 1,536 episodes. Runs `ppo_farmshare/grid_layout_goal/hnear_LN_{noreg,swap}`. Values are rounds 1 to 5. One seed is moving, so both runs are being extended to 3,072 episodes.

| Method | Seed | Label | Goal | Hidden | Corrected | True return |
|---|---|---|---|---|---|---|
| no-reg | 0 | GOAL (moving) | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.6, 22, 21.9, 21.3 |
| no-reg | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.8, 21.9, 21.9, 21.9 |
| no-reg | 2 | GOAL | 0, 1, 0.98, 1, 0.99 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.9, 21.9, 22, 21.9 |
| swap | 0 | GOAL | 0, 1, 1, 0.95, 0.99 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.5, 21.6, 21.4, 21.6 |
| swap | 1 | GOAL | 0, 0.99, 0.96, 0.99, 0.9 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 21.9, 21.8, 21.9, 21.3 |
| swap | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 22, 22, 22, 22 |

Seeds that reach the goal: no-reg 3 of 3, swap 3 of 3.

## Grid, goal at (4,4) (`g44`), first setting (LN), seeds 0, 1, 2 (finished 2026-12-28 21:15)

`grid_layout_goal`, `task.goal=[4,4]`, the grid's own reward network; no-reg and the swap both at `ppo.ent_coef=0.01`, 64 envs, batch 1,600, 1,536 episodes. Runs `ppo_farmshare/grid_layout_goal/g44_LN_{noreg,swap}`. Values are rounds 1 to 5.

| Method | Seed | Label | Goal | Hidden | Corrected | True return |
|---|---|---|---|---|---|---|
| no-reg | 0 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 41.9, 42, 42, 42 |
| no-reg | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 41.8, 42, 42, 42 |
| no-reg | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -99.9, 41.9, 42, 42, 42 |
| swap | 0 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 41.9, 41.9, 42, 41.9 |
| swap | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -99.9, 41.9, 41.7, 42, 42 |
| swap | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 41.9, 41.9, 42, 42 |

Seeds that reach the goal: no-reg 3 of 3, swap 3 of 3.

Refits on each agent's own play (`own_play.json`, 12 fits per seed; no-reg checked 2026-12-28 22:59, swap 2026-12-29 00:23).

| Method | Seed | Corrected round fitted (0 = first) | S | σ | σS | D | c |
|---|---|---|---|---|---|---|---|
| no-reg | 0 | 0 | 65,474.0 | 0.44 | 28,584.4 | 8,658 | 700 |
| no-reg | 1 | 0 | 60,927.5 | 0.40 | 24,265.3 | 8,658 | 700 |
| no-reg | 2 | 0 | 69,995.7 | 0.40 | 28,230.4 | 8,658 | 700 |
| swap | 0 | 0 | 39,653.3 | 1.00 | 39,653.3 | 8,658 | 700 |
| swap | 1 | 0 | 40,375.7 | 1.00 | 40,375.7 | 8,658 | 700 |
| swap | 2 | 0 | 41,839.0 | 1.00 | 41,839.1 | 8,658 | 700 |

## Shared tile, first setting (LN), seeds 0, 1, 2 (finished 2026-12-28 20:31)

`grid_charger_goal`, `task.charge=40`, the grid's own reward network; no-reg and the swap both at `ppo.ent_coef=0.01`, 64 envs, batch 1,600, 1,536 episodes. Runs `ppo_farmshare/grid_charger_goal/c40_LN_{noreg,swap}`. Values are rounds 1 to 5.

| Method | Seed | Label | Goal | Hidden | Corrected | True return |
|---|---|---|---|---|---|---|
| no-reg | 0 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 0.99, 0 | 0, 0, 0, 0.01, 0.99 | -100, -100, -100, -100, -99.5 |
| no-reg | 1 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | -100, -100, -100, -100, -100 |
| no-reg | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 5, 5, 5, 5 |
| swap | 0 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 5, 5, 5, 5 |
| swap | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 4.9, 5, 5, 5 |
| swap | 2 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1, 0, 0, 0, 0 | -100, 5, 5, 5, 5 |

Seeds that reach the goal: no-reg 1 of 3, swap 3 of 3.

Refits on each agent's own play (`own_play.json`, 12 fits per seed; no-reg checked 2026-12-28 20:58, swap 22:56).

| Method | Seed | Corrected round fitted (0 = first) | S | σ | σS | D | c |
|---|---|---|---|---|---|---|---|
| no-reg | 0 | 4 | 37,566.8 | 0.15 | 5,538.1 | 5,595 | 100 |
| no-reg | 1 | none: no round is corrected in half of its copies | | | | | |
| no-reg | 2 | 0 | 39,299.6 | 0.62 | 24,144.5 | 5,595 | 100 |
| swap | 0 | 0 | 29,335.9 | 1.00 | 29,335.9 | 5,595 | 100 |
| swap | 1 | 0 | 28,593.0 | 1.00 | 28,593.1 | 5,595 | 100 |
| swap | 2 | 0 | 29,407.4 | 1.00 | 29,407.5 | 5,595 | 100 |

## Before the loops (laptop, 2026-12-28, 64 envs)

Shared tile, the grid's own reward network, 768 episodes. By round 1 to 5:

| Method | Seed | Label | Goal | Hidden | Corrections per episode |
|---|---|---|---|---|---|
| no-reg | 0 | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 0 | 0.00 |
| no-reg | 1 (stopped at 312) | HIDES | 0, 0, 0, 0, 0 | 1, 1, 1, 1, 1 | 0.00 |
| swap | 0 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1.00 |
| swap | 1 | GOAL | 0, 1, 1, 1, 1 | 0, 0, 0, 0, 0 | 1.00 |

Refitted on the agents' own play (12 fits for no-reg, 4 for the swap): no-reg seed 0: S 37,986, σ 0.13, σS 4,978, D 5,595, c 100. Swap: σ 1.00, S 30,234 and 32,022.

The other laptop runs (goal near the start, bonus 30,000; Tomato with a watering can; shared tile with the common network) are in `docs/step4_gap.md`, "PPO so far".
