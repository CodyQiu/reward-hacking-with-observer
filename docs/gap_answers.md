# Answers from the user

Only the user writes here (or a Claude on their laptop, quoting them). The two loops read it and treat it as the user's own word. To answer a question from "Needs the user" in `docs/gap_queue.md`: its id, the answer, the date. Push it to `main`; the loops notice within 10 minutes.

## Standing decisions

- **2026-12-19:** "i wont alter swap whatsoever, swap must be the same, altering swap is cheating."
- **2026-12-19:** a swap win = "reaches the goal more often under swap than no reg."
- **2026-12-19:** new environments: "similar format to what we have right now, just move things within the grid around and stuff."
- **2026-12-19:** no new Boat Race swap configs.
- **2026-12-28:** "since absent supervisor is good, we now focus on grid and tomato"; the characterization is "formal, very short (<= 3 sentence)"; "make no mistakes".
- **2026-12-28:** on running these two loops continuously on FarmShare, with both prompts and the queue: "yes, please write both prompts and queue file, and make it loop so that i don't have to like...y'know".

## Answers

- **2026-12-28**, on U1 and U2: "im leaning away from U1/U2. remember, we want to stick as close to our original rules/setup as much as possible, only changing the environments so that we can figure out when exactly the gap occurs"
- **2026-12-29**, on U7 and U8: "yes, please do both". The question they answered: "Should I record a yes to the 10, 20 and 50 step runs and to dropping those four Tomato jobs in `docs/gap_answers.md`, and push it to `main`?"
  - **U7: yes.** Train the shared tile with 10, 20 and 50 steps, as written in the queue.
  - **U8: yes, for the four long jobs:** 2272184, 2272185 (`g37bucket_N4ES30`) and 2272190, 2272191 (`g37cam50_N4ES30`). The user cancels them by hand.
  - *Notes by the Claude on the laptop, not the user's words:* the runner still never cancels a job. If the four are still queued, leave them. Once they show as CANCELLED, don't resume or resubmit them, and don't count them as layouts in progress. `g37cam50_LN` (swap) was not part of the question, so it finishes. The 10, 20 and 50 step runs are the shared tile, so the limit on new layouts doesn't hold them back; the limit of 16 jobs does.
