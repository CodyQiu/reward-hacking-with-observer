#!/bin/bash
# Commit and push the gap search's notes and results (only the runner calls this; docs/gap_runner_prompt.md):
#   bash scripts/farmshare/gap_commit.sh "<message>" [extra path ...]
# Stages the gap notes, the researcher's scripts, the exact screens and each run's small files; a seed's own directory only once
# it has finished, because a running seed rewrites it every 24 episodes. logs.npz and model.zip are git-ignored. Extra paths: a
# bug fix and its test. Pulls by merge, never by rebase or stash (a stash would cut a running worker off from its log file).
set -euo pipefail
cd "$(dirname "$0")/../.."
MSG=${1:?commit message}; shift
# the directory listing is current on NFS, where -f can keep answering for a renamed file (scripts/farmshare/step4_commit.sh)
finished() { local f; for f in "${1%/}"/*; do [[ ${f##*/} == metrics.json ]] && return 0; done; return 1; }
for p in docs/gap_queue.md docs/gap_research.md docs/gap_results.md docs/gap_runner_log.md docs/gap_answers.md docs/step4_gap.md \
         experiments/research results/step4/gap/specs results/step4/gap/figures "$@"; do
  [[ -e $p ]] && git add -A -- "$p"
done
for d in results/step4/gap/*/; do
  case $d in */ppo/|*/ppo_runs/|*/ppo_farmshare/|*/specs/|*/figures/) ;; *) git add -A -- "$d" ;; esac
done
for r in results/step4/gap/ppo_farmshare/*/*/; do
  [[ -d $r ]] || continue
  for f in "$r"overrides.json "$r"gap_readout.json "$r"own_play.json "$r"STOPPED "$r"seed*.log; do [[ -f $f ]] && git add -- "$f"; done
  [[ -d ${r}step4_br ]] && git add -A -- "${r}step4_br"
  for s in "$r"seed*/; do
    [[ -d $s ]] || continue
    if finished "$s"; then git add -A -- "$s"
    else for f in config.json progress.json; do [[ -f $s$f ]] && git add -- "$s$f"; done; fi
  done
done
for f in results/step4/gap/ppo_farmshare/*/runs.csv; do [[ -f $f ]] && git add -- "$f"; done
MAX=$((50 * 1024 * 1024))
while IFS= read -r -d '' f; do
  if (( $(git cat-file -s ":$f") > MAX )); then git reset -q -- "$f"; echo "not committed (over 50 MiB): $f" >&2; fi
done < <(git diff --cached --name-only -z --diff-filter=AM)
if git diff --cached --quiet; then echo "nothing new to commit"
else git commit -q -m "$MSG" -m "Co-Authored-By: Claude <noreply@anthropic.com>"; fi
if ! git pull -q --no-rebase --no-edit --ff; then
  [[ -e $(git rev-parse --git-path MERGE_HEAD) ]] && git merge --abort
  echo "PULL FAILED: committed here, not pushed. Put it in the log's flags." >&2; exit 1
fi
git push -q
git log --oneline -1
