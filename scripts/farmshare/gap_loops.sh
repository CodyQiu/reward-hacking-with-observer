#!/bin/bash
# The two Claude loops of the gap search, on a FarmShare login node (docs/gap_queue.md says what they work on):
#   the runner      submits, resumes, reads out and logs PPO runs, commits and pushes   (docs/gap_runner_prompt.md)
#   the researcher  explains the results, brainstorms, queues the next experiments      (docs/gap_researcher_prompt.md)
#
#   bash scripts/farmshare/gap_loops.sh start      start both in the background (tmux); you can log out
#   bash scripts/farmshare/gap_loops.sh start runner    only the runner (when the researcher is a chat of yours)
#   bash scripts/farmshare/gap_loops.sh status     are they alive, what was found, what waits for you
#   bash scripts/farmshare/gap_loops.sh stop       both stop after what they are doing now; Slurm jobs keep running
#   bash scripts/farmshare/gap_loops.sh once <runner|researcher>    one iteration in the foreground (a test)
#
# How it loops. Each iteration is a fresh "claude -p" that reads its prompt and the notes, does one round of work and ends. This
# script checks every 10 minutes, without using Claude, whether there is a reason to start one:
#   runner      a job of yours left the queue; the queue file or your answers changed; new commits on GitHub; or 6 h passed
#   researcher  a new result or answer (results at most every 3 h); or 24 h passed
# A failed iteration (usage limit, network) is retried after 30 min, then more slowly. Caps per 24 h, only
# against a runaway loop: RUNNER_CAP (100), RESEARCHER_CAP (6). At 24 the runner sat idle for 13 h on 2026-12-29.
# Both stop by themselves once docs/gap_research.md says "Status: DONE". They run in Claude Code's auto mode with every
# permission prompt answered "no"; neither may edit the files that define the methods.
# Models: RUNNER_MODEL (sonnet), RUNNER_EFFORT (medium), RESEARCHER_MODEL (opus), RESEARCHER_EFFORT (max).
#
# State, in logs/gap_loops/ (nothing is ever deleted; an empty marker file means "no"):
#   <who>.alive touched while the loop lives   <who>.busy an iteration is running   <who>.done the last one that worked
#   <who>.files, researcher.answers, jobs.seen, remote.seen: what that one had seen   STOP non-empty: stop both
set -uo pipefail
cd "$(dirname "$0")/../.."
ME=scripts/farmshare/gap_loops.sh; L=logs/gap_loops; mkdir -p "$L"
RUNNER_MODEL=${RUNNER_MODEL:-sonnet}; RUNNER_EFFORT=${RUNNER_EFFORT:-medium}
RESEARCHER_MODEL=${RESEARCHER_MODEL:-opus}; RESEARCHER_EFFORT=${RESEARCHER_EFFORT:-max}
RUNNER_CAP=${RUNNER_CAP:-100}; RESEARCHER_CAP=${RESEARCHER_CAP:-6}           # starts per 24 h
POLL=${GAP_POLL:-600}; RETRY=${GAP_RETRY:-1800}                    # seconds; smaller only in tests/test_gap_loops.sh
say() { echo "$(date '+%F %T') $*"; }
age() { if [[ -e $1 ]]; then echo $(( $(date +%s) - $(date -r "$1" +%s) )); else echo 999999999; fi; }   # seconds since touched
sum() { cat "$@" 2>/dev/null | cksum; }
alive() { [[ "$(cat "$L/$1.alive" 2>/dev/null)" == yes ]] && (( $(age "$L/$1.alive") < 3 * POLL + 120 )); }
jobs_now() { local j; j=$(squeue -h -u "$USER" -o %i) || return 1; sort <<< "$j"; }          # fails if Slurm does not answer
started_today() { awk -v t="$(date +%s)" '$1 > t - 86400' "$L/$1.starts" 2>/dev/null | wc -l | tr -d ' '; }
cap_of() { if [[ $1 == runner ]]; then echo "$RUNNER_CAP"; else echo "$RESEARCHER_CAP"; fi; }
inputs() {   # the notes that wake a loop
  case $1 in runner) sum docs/gap_queue.md docs/gap_answers.md ;; researcher) sum docs/gap_results.md docs/gap_answers.md ;; esac
}

due() {   # prints why an iteration should start now; status 1 = nothing to do
  local who=$1 since remote gone
  [[ -e $L/$who.done ]] || { echo "the first iteration"; return 0; }
  since=$(age "$L/$who.done")
  if [[ "$(inputs "$who")" != "$(cat "$L/$who.files" 2>/dev/null)" ]]; then
    if [[ $who == researcher ]]; then
      [[ "$(sum docs/gap_answers.md)" == "$(cat "$L/researcher.answers" 2>/dev/null)" ]] || { echo "the user answered (docs/gap_answers.md)"; return 0; }
      (( since < 3 * 3600 )) || { echo "new results (docs/gap_results.md)"; return 0; }
    elif ! { [[ -s $L/researcher.busy ]] && alive researcher; }; then echo "the queue or the user's answers changed"; return 0; fi
  fi
  if [[ $who == runner ]]; then
    if jobs_now > "$L/jobs.now" 2>/dev/null; then
      gone=$(comm -23 "$L/jobs.seen" "$L/jobs.now" 2>/dev/null | tr '\n' ' ')
      [[ -z ${gone// /} ]] || { echo "jobs that left the queue: $gone"; return 0; }
    fi
    remote=$(git ls-remote origin refs/heads/main 2>/dev/null | cut -f1)
    if [[ -n $remote && $remote != "$(cat "$L/remote.seen" 2>/dev/null)" ]] && ! git merge-base --is-ancestor "$remote" HEAD 2>/dev/null; then
      echo "new commits on GitHub"; return 0; fi
    (( since < 6 * 3600 )) || { echo "6 hours since the last iteration"; return 0; }
  else
    (( since < 24 * 3600 )) || { echo "a day since the last iteration"; return 0; }
  fi
  return 1
}

iterate() {   # one fresh Claude; returns its exit status
  local who=$1 why=$2 model effort limit rc pid out files answers
  # for both: the files that define the methods, the audit and the criteria are read-only, and so are the user's answers
  local deny=(ScheduleWakeup CronCreate "Bash(scancel *)" "Edit(src/pbrr_core.py)" "Edit(src/step3/pbrr.py)" "Edit(src/step3/protocol.py)"
              "Edit(src/step3/goal.py)" "Edit(docs/gap_answers.md)")
  local allow=()
  if [[ $who == runner ]]; then
    model=$RUNNER_MODEL effort=$RUNNER_EFFORT limit=2h
    allow=("Bash(bash scripts/farmshare/step4_gap.sh *)" "Bash(bash scripts/farmshare/gap_commit.sh *)" "Bash(squeue *)" "Bash(sacct *)")
    deny+=("Edit(docs/gap_queue.md)" "Edit(docs/gap_research.md)" "Edit(docs/step4_gap.md)")
  else
    model=$RESEARCHER_MODEL effort=$RESEARCHER_EFFORT limit=5h
    allow=("Bash(bash scripts/farmshare/step4_gap.sh status)" WebSearch WebFetch)
    deny+=("Bash(sbatch *)" "Bash(git commit *)" "Bash(git push *)" "Bash(git pull *)" "Bash(bash scripts/farmshare/submit.sh *)"
           "Bash(bash scripts/farmshare/run_cmd.sh *)" "Bash(bash scripts/farmshare/gap_commit.sh *)" "Edit(src/**)" "Edit(scripts/**)"
           "Edit(docs/gap_results.md)" "Edit(docs/gap_runner_log.md)")
  fi
  # what this iteration reacts to, noted before it starts: whatever changes meanwhile starts the next one
  files=$(inputs "$who"); answers=$(sum docs/gap_answers.md)
  if [[ $who == runner ]]; then
    jobs_now > "$L/jobs.before" 2>/dev/null || : > "$L/jobs.before"
    git ls-remote origin refs/heads/main 2>/dev/null | cut -f1 > "$L/remote.before"
  fi
  date +%s >> "$L/$who.starts"; echo yes > "$L/$who.busy"
  out=$L/$who.$(date +%Y%m%d-%H%M%S).out; say "$who starts: $why -> $out"
  { echo "Started by $ME on $(date '+%F %H:%M'). Reason: $why."; echo; cat "docs/gap_${who}_prompt.md"; } |
    CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=3600000 timeout -k 60 "$limit" claude -p --model "$model" --effort "$effort" \
      --permission-mode auto --permission-prompts none --allowedTools "${allow[@]}" --disallowedTools "${deny[@]}" > "$out" 2>&1 &
  pid=$!
  while kill -0 "$pid" 2>/dev/null; do echo yes > "$L/$who.alive"; sleep "$(( POLL < 5 ? 1 : 5 ))"; done
  wait "$pid"; rc=$?
  : > "$L/$who.busy"; tail -n 5 "$out" | cut -c1-400
  if (( rc == 0 )); then
    echo "$files" > "$L/$who.files"; echo "$answers" > "$L/$who.answers"; date > "$L/$who.done"
    if [[ $who == runner ]]; then     # seen = before + after, so a job that ended meanwhile starts the next iteration
      jobs_now > "$L/jobs.after" 2>/dev/null || : > "$L/jobs.after"
      cat "$L/jobs.before" "$L/jobs.after" | sort -u > "$L/jobs.seen"; cat "$L/remote.before" > "$L/remote.seen"
    fi
  fi
  say "$who ended, status $rc"
  return "$rc"
}

loop() {
  local who=$1 cap fails=0 why next=0 pause; cap=$(cap_of "$who")
  trap 'echo no > "$L/$who.alive"; : > "$L/$who.busy"' EXIT
  echo "$(hostname), pid $$" > "$L/$who.where"; say "$who loop on $(hostname), pid $$"
  while true; do
    echo yes > "$L/$who.alive"
    [[ -s $L/STOP ]] && { say "$who stops (gap_loops.sh stop)"; return 0; }
    grep -q '^Status: DONE' docs/gap_research.md && { say "$who stops: docs/gap_research.md says DONE"; return 0; }
    # the researcher waits for the runner's first pass; neither starts more often than its cap per day
    if (( $(date +%s) >= next && $(started_today "$who") < cap )) && { [[ $who == runner ]] || [[ -e $L/runner.done ]]; } && why=$(due "$who"); then
      if iterate "$who" "$why"; then fails=0
      else
        fails=$((fails + 1)); pause=$(( RETRY * (fails < 6 ? fails : 6) )); next=$(( $(date +%s) + pause ))
        say "$who: failure $fails in a row; next try in $((pause / 60)) min"
      fi
    fi
    sleep "$POLL"
  done
}

case ${1:-} in
  start)
    who=${2:-runner researcher}
    case $who in "runner researcher"|runner|researcher) ;; *) echo "start, start runner, or start researcher" >&2; exit 1 ;; esac
    for c in tmux claude squeue timeout git; do command -v "$c" > /dev/null || { echo "$c is not installed on $(hostname)" >&2; exit 1; }; done
    [[ -x .venv/bin/python ]] || { echo "no .venv here: run this in ~/reward-hacking-with-observer" >&2; exit 1; }
    claude --help 2>&1 | grep -q -- --permission-prompts || { echo "this Claude Code is too old for unattended runs: run 'claude update', then start again" >&2; exit 1; }
    for w in $who; do if alive $w; then echo "the $w is already running on $(cat "$L/$w.where")" >&2; exit 1; fi; done
    n=$(pgrep -u "$USER" -x claude | wc -l | tr -d ' ')
    (( n == 0 )) || echo "note: $n other Claude session(s) of yours run on this node. Close any old loop: only the runner may submit and push here."
    : > "$L/STOP"
    for w in $who; do
      tmux new-session -d -s "gap-$w" "RUNNER_CAP=$RUNNER_CAP RESEARCHER_CAP=$RESEARCHER_CAP RUNNER_MODEL=$RUNNER_MODEL RUNNER_EFFORT=$RUNNER_EFFORT RESEARCHER_MODEL=$RESEARCHER_MODEL RESEARCHER_EFFORT=$RESEARCHER_EFFORT bash $ME loop $w 2>&1 | tee -a $L/$w.log" || exit 1
    done
    echo "started on $(hostname): $who (the researcher waits for the runner's first pass). You can log out."
    echo "look in with: bash $ME status" ;;
  loop|once)
    who=${2:-}; [[ $who == runner || $who == researcher ]] || { echo "runner or researcher?" >&2; exit 1; }
    if alive "$who"; then echo "the $who loop is already running on $(cat "$L/$who.where")" >&2; exit 1; fi
    if [[ $1 == once ]]; then iterate "$who" "a test by the user"; rc=$?; echo no > "$L/$who.alive"; exit $rc; fi
    loop "$who" ;;
  stop) echo stop > "$L/STOP"; echo "both loops stop within 10 minutes, or when their current iteration ends; Slurm jobs keep running" ;;
  status)
    for w in runner researcher; do
      if alive $w; then s="running on $(cat "$L/$w.where")"; [[ -s $L/$w.busy ]] && s+=", working right now"
      else s="NOT RUNNING (last seen on $(cat "$L/$w.where" 2>/dev/null || echo "no machine yet"))"; fi
      echo "$w: $s; last finished iteration: $(cat "$L/$w.done" 2>/dev/null || echo none); $(started_today $w) of at most $(cap_of $w) starts used in the last 24 h"
      tail -n 1 "$L/$w.log" 2>/dev/null | grep failure
    done
    echo; awk '/^## / { n++ } n < 2' docs/gap_research.md; awk '/^## / { p = /^## Needs the user/ } p' docs/gap_queue.md ;;
  *) awk 'NR > 1 { if (!/^#/) exit; print }' "$ME"; exit 1 ;;
esac
