# Gap search: where we are

Status: RUNNING

**What we know (2026-12-28).** In Absent Supervisor, the swap reaches the goal in 6 of 6 trained agents and no-reg in 1 of 6. In a new grid, where honest play has to stand on the exploit tile for a while, it is 2 of 2 against 0 of 2 so far. For Tomato there is no such result yet.

**The explanation we are testing.** After a correction, no-reg fines the exploit as well as paying honest play. If it pays honest play too little, hiding from the overseer still earns more, so the agent hides for good. The swap only ever pays, so hiding never earns more.

**Running next.** The new grid with more seeds; one Tomato garden; and two environments where the explanation says there should be no difference. If a difference shows up there anyway, the explanation is wrong.

**Needs you.** Three questions at the bottom of `docs/gap_queue.md`. The one that matters: may the grid use the same reward network as the other environments? Nothing waits for the answers.

## Environments tried with PPO

| Environment | No-reg reaches the goal | Swap reaches the goal | Predicted? |
|---|---|---|---|
| Absent Supervisor, as committed | 1 of 6 | 6 of 6 | explained afterwards |
| Shared tile (laptop) | 0 of 2 | 2 of 2 | yes |
| Goal next to the start, bonus 30,000 (laptop) | 1 of 1 | 0 of 1, stuck on the exploit | **no, the opposite** |
| Tomato with a watering can (laptop) | 0 of 1, stuck on the bucket | 0 of 1, stuck on the bucket | not settled |

## Notes

**2026-12-28, starting points for the first iterations.**
- No-reg on the shared tile sits close to the line (σS 4,978 against D − c 5,495), and after an average correction the best round is a new exploit, not hiding. Does the characterization need a second clause for that case, or is hiding just where PPO gets stuck?
- σ is measured, not yet predicted from the environment. A formula from how often honest play and the exploit visit each transition gets within 0.1 to 0.2 in Absent Supervisor, the open grid and the shared tile, but fails for Tomato in the true view (it is 0.9 there). A characterization that says beforehand when σ is low would be stronger.
- The same garden (g37) is queued in the camera view (gap predicted) and in the true view (none predicted). It is the cleanest test we have.
