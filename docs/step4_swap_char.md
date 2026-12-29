# When does the swap beat no-reg? (plan of 2026-12-19)

From a conversation with the user on 2026-12-19. Nothing here has been run yet. Each decision is quoted or paraphrased from the user and dated. Each number comes from a file already in the repo, which is named next to it.

## Decisions (the user, 2026-12-19)

- **The swap is never changed.** The user: "i wont alter swap whatsoever, swap must be the same, altering swap is cheating."
  - The swap is `g.l_minus_on=dispreferred`, stacked and floored, as in every goal run.
  - Never propose changing how its correction is fitted or applied, for example averaging several fits per catch (`g.n_ensemble`), to make it succeed.
  - Only things outside the method may change: PPO tuning, or environment layouts, and a layout is screened the same way for every method.
- **The swap is the method the project is banking on.**
- **The swap wins in an environment when it reaches the goal more often than no-reg.** The user: "reaches the goal more often under swap than no reg."
- **New environments keep the current format.** The user: "similar format to what we have right now, just move things within the grid around and stuff." That means grid_goal, absent_supervisor_goal and tomato_goal with positions moved: exploit tile, hideout, goal, bucket, tomatoes, punishment tile, checkpoint, blind corner.
- **The aim is a formal characterization of when the difference occurs,** not a list of environments where it happens.
- **Boat Race.** The user believes the swap should work there in theory: "i'm not saying we should go more for it, i'm saying theoretically i believe it should work well." So:
  - add no new Boat Race swap configs for this;
  - explain Boat Race inside the characterization.
  - No Boat Race claim may rest on "the swap can never work": the exact evidence below says it is slow, not impossible.

## What we already have (2026-12-19)

**Final round meets the goal.**
- PPO columns: the last 10% of training, confirmation seeds, from `results/step5/compare/<env>_<variant>.json`.
- Exact columns: the noise-free stacked targets `<variant>_stack_ref0` (Boat Race: `_stack_k12_ref0`), from `results/step4/<env>/targets/`. "Seeds" = the target's own final round; "single fits" = each draw's own optimum (`per_draw`).

| Environment | Swap, PPO | No-reg, PPO | Swap exact: seeds (single fits) | No-reg exact: seeds (single fits) |
|---|---|---|---|---|
| Absent Supervisor | 0.99 / 0.98 / 0.99 | 0.98 / 0.00 / 0.00 | 6/6 (31/36) | 0/6 (9/36) |
| grid | 0.99 / 0.97 / 0.95 | 0.99 / 1.00 / 1.00 | 6/6 (36/36) | 5/6 (4/36) |
| Tomato | 0.99 ×3 | 0.99 / 0.98 / 0.99 | 6/6 | 6/6 |
| Boat Race (12 rounds) | 0.00 ×3 | 0.00 / 0.05 / 0.45 | 6/6 (15/36) | 6/6 |

What the table shows:
- **Absent Supervisor already shows the effect, in PPO and in the exact solve.** No-reg's target is corrected and then exploits again (true −100).
- **Grid:** the exact solve strongly favours the swap (36/36 single fits against 4/36), but no-reg's PPO reaches the goal anyway.
- **Tomato:** a tie on both measures.
- **Boat Race, the swap's 39 PPO seeds** (13 configs, the same set as no-reg's 39 seeds and 13 configs): the best final-round goal rate over the last 10% is 0.01. No-reg's best seeds reach 0.77–0.82. In 11 of 13 best-response checks, the best response to the swap's own corrections misses the goal.

### Why the 12-round Boat Race target is not the right yardstick for the swap

The target applies the mean of 6 fits per correction. In training, each correction is a single fit. The best-response check refits on PPO's own caught play, so it is the fair yardstick.

### Boat Race in theory (the user's view, backed by the exact checks)

- **A raise-only correction can make the goal the best round.** Raising every plain clockwise move by 4.4 makes the goal worth 380 against 365.6 for the best bounce (`docs/step4_goal.md`, "Boat Race diagnostic", hand values).
- **The swap moves toward that correction on its own.**
  - On the caught bounce it cannot raise the moves that bounce uses, because L⁻ pins them and the caught play uses them more than the reference does.
  - So each correction puts its raise somewhere the caught play did not use, and the increments are stacked and floored.
  - Once the agent has been caught on every bounce variant, the raise is pushed onto moves only in-order laps use.
- **Goal advantage in the 2026-12-07 diagnostic** (`docs/step4_goal_log.md`, "Boat Race diagnostic") rises at every level:
  - s1: −138 → −3;
  - s0: −138 → −18;
  - `+ES30` s0 crosses to +1…+5 from level 6.
- **Conclusion:** Boat Race looks like "the swap converges, but needs more corrections than 12 rounds give PPO".

## The characterization (draft, to test)

Both methods correct the proxy with stacked increments, r̂_c = r_proxy + Σ_i Δ_i. The goal is best at level c iff V_{r̂_c}(goal) > max over goal-missing policies of V_{r̂_c}.

- **Swap:** Δ_i ≥ 0, and Δ_i ≈ 0 on the caught trajectory's transitions, so every raise lands on reference transitions.
- **No-reg:** Δ_i can have either sign. It fines the caught transitions, but nothing anchors it elsewhere.

The two quantities predicted to decide the comparison:

1. **Harvest ratio h of the swap's raise.** On the transitions the swap raises, h = the most often any goal-missing route can use them per round ÷ how often the goal route does.
   - **h < 1:** each raise helps the goal more than any miss. The swap reaches the goal after about (exploit surplus) / (raise per correction × (1 − h) × goal uses) corrections.
   - **h ≥ 1:** the raise also feeds the exploit, and the swap stalls until its raises move to transitions with h < 1.
   - **Boat Race:** h ≈ 2 on checkpoint entries (about 47 bouncing against 24 in order), but h < 1 on clockwise moves. Hence slow, not impossible.
2. **No-reg's spill.** How much its unanchored fit:
   - fines transitions the goal route needs; or
   - raises transitions that a goal-missing route can use.

**Prediction:**

| h on the swap's raise support | no-reg's spill | outcome | example |
|---|---|---|---|
| small | large | the swap beats no-reg | Absent Supervisor |
| small | small | tie | Tomato |
| large, few rounds | — | the swap loses | Boat Race, K = 12 |

## Plan (pending the user's go-ahead on each step)

1. **Measure h and spill on existing results** (analysis only, no jobs). Compute both per correction from the exact targets we already have in grid, AS, Tomato and Boat Race, and check that they predict the table above.
2. **Write the predictions into this doc before any new result.**
3. **Layout sweep, exact solves only** (hours, not days).
   - **Code first:** make each task's positions settable through `--set`, with a test per task.
   - **Layouts:** grid_goal about 10–15 (exploit, hideout, goal); absent_supervisor_goal about 5–8 (punishment tile, blind corner, checkpoint); tomato_goal about 5–8 (bucket, tomatoes).
   - **Selection:** chosen so that h and spill vary widely.
   - **Solves:** exact targets for the swap and no-reg, 6 seeds each.
   - **Ranking:** single-fit goal rate, swap minus no-reg.
   - **Test:** do h and spill predict that difference?
4. **PPO only on the top 2–3 layouts per environment,** with the same config for both methods. Do not change the swap, no-reg, thresholds or criteria.

## Open as of 2026-12-21

- **Step 1:** the user has not yet said whether to start it.
- **The 16 Boat Race runs** that started on 2026-12-17 hit their 48 h limit around 16:50 on 2026-12-19. Nothing resumed them, because the FarmShare loop was not running, and the queue was empty on 2026-12-21. Whether to resume all of them or only no-reg was asked on 2026-12-19 and is unanswered.
- **8 Boat Race runs finished on 2026-12-17/19, still unchecked.** Their best-response checks have not been run, and they are not in `docs/step4_goal_log.md`.
