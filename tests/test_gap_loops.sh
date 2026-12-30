#!/bin/bash
# Test of scripts/farmshare/gap_loops.sh and gap_commit.sh in a throwaway copy, with stand-ins for claude, squeue and timeout:
# no Claude is started, no job submitted, nothing pushed. About 70 s.      bash tests/test_gap_loops.sh
set -uo pipefail
cd "$(dirname "$0")/.."
T=$(mktemp -d); SRC=$PWD; ok=0; bad=0
check() { if eval "$2"; then ok=$((ok + 1)); else bad=$((bad + 1)); echo "FAIL $1"; fi; }
git init -q --bare "$T/remote.git"; git -C "$T/remote.git" symbolic-ref HEAD refs/heads/main
git init -q "$T/repo"; cd "$T/repo" || exit 1
git checkout -q -b main; git config user.email test@example.com; git config user.name test
mkdir -p docs scripts/farmshare results/step4/gap bin
cp "$SRC"/scripts/farmshare/gap_*.sh scripts/farmshare/; cp "$SRC"/docs/gap_*.md docs/; echo x > docs/step4_gap.md
printf 'logs/\nbin/\n' > .gitignore
git add -A; git commit -qm start; git remote add origin "$T/remote.git"; git push -q -u origin main
# stand-ins: claude records its arguments and prompt and does what $T/act says; squeue lists the ids in $T/jobs
cat > bin/claude <<X
#!/bin/bash
printf '%s\n' "\$@" > "$T/args"; cat > "$T/prompt"; echo run >> "$T/calls"; . "$T/act"
X
printf '#!/bin/bash\ncat "%s/jobs"\n' "$T" > bin/squeue
printf '#!/bin/bash\nshift 3\nexec "$@"\n' > bin/timeout
chmod +x bin/*; export PATH=$T/repo/bin:$PATH USER=${USER:-test} GAP_POLL=1 GAP_RETRY=5
calls() { wc -l < "$T/calls" | tr -d ' '; }
: > "$T/calls"; echo 101 > "$T/jobs"; echo 'echo done' > "$T/act"
G=scripts/farmshare/gap_loops.sh; L=logs/gap_loops

bash $G loop runner > "$T/runner.log" 2>&1 & A=$!
sleep 5; check "the first iteration starts, then nothing without a reason" '[[ $(calls) == 1 ]]'
check "the prompt is passed whole, with the reason" 'grep -q "Reason: the first iteration" "$T/prompt" && grep -q "Rules for a finished pair" "$T/prompt"'
check "auto mode, prompts answered no, the methods read-only" 'grep -qx auto "$T/args" && grep -qx none "$T/args" && grep -qx "Edit(src/pbrr_core.py)" "$T/args"'
check "the loop counts as alive" 'grep -q "^runner: running on" <<< "$(bash $G status)"'
check "a second loop is refused" '! bash $G loop runner > /dev/null 2>&1'
echo 102 >> "$T/jobs"; sleep 3; check "a new job alone is no reason" '[[ $(calls) == 1 ]]'
echo 102 > "$T/jobs"; sleep 4; check "a job that left the queue is" '[[ $(calls) == 2 ]] && grep -q "left the queue: 101" "$T/prompt"'
echo "- new item" >> docs/gap_queue.md; sleep 4; check "so is a changed queue" '[[ $(calls) == 3 ]] && grep -q "queue or the user" "$T/prompt"'
echo 'echo 103 >> "'"$T"'/jobs"; echo "- answer" >> docs/gap_answers.md' > "$T/act"; : > "$T/jobs"
sleep 4; echo 'echo done' > "$T/act"; sleep 4; check "what changes during an iteration starts the next" '(( $(calls) >= 5 ))'
n=$(calls); sleep 3; check "then it is quiet again" '[[ $(calls) == "$n" ]]'
git clone -q "$T/remote.git" "$T/laptop"; ( cd "$T/laptop" && git config user.email t@example.com && git config user.name t && echo y > from_laptop && git add -A && git commit -qm laptop && git push -q )
sleep 4; check "new commits on GitHub are a reason, once" '[[ $(calls) == $((n + 1)) ]] && grep -q "new commits" "$T/prompt"'
echo 'exit 1' > "$T/act"; echo "- more" >> docs/gap_queue.md; sleep 4; n=$(calls)
check "a failed iteration waits before the next try" 'grep -q "failure 1 in a row" "$T/runner.log" && [[ $(calls) == "$n" ]]'
echo 'echo done' > "$T/act"; sleep 6; check "and is tried again" '[[ $(calls) == $((n + 1)) ]]'

bash $G loop researcher > "$T/researcher.log" 2>&1 & B=$!
sleep 4; check "the researcher runs once, without submit or push" 'grep -q "researcher ended, status 0" "$T/researcher.log" && grep -qx "Bash(git push \*)" "$T/args" && grep -qx "Edit(src/\*\*)" "$T/args"'
n=$(calls); echo "result" >> docs/gap_results.md; sleep 3; check "new results wait until 3 h have passed" '[[ $(calls) == "$n" ]]'

mkdir -p results/step4/gap/ppo_farmshare/e/r/seed0 results/step4/gap/ppo_farmshare/e/r/seed1
for s in 0 1; do echo '{}' | tee results/step4/gap/ppo_farmshare/e/r/seed$s/{config.json,progress.json,rounds.csv} > /dev/null; done
echo '{}' > results/step4/gap/ppo_farmshare/e/r/seed0/metrics.json
bash scripts/farmshare/gap_commit.sh "test commit" > /dev/null 2>&1; rc=$?
check "the commit merges the laptop's commit and is pushed" '[[ $rc == 0 && $(git rev-parse HEAD) == $(git -C "$T/remote.git" rev-parse main) && -e from_laptop ]]'
check "a running seed is committed only in part" 'git ls-files | grep -q r/seed0/rounds.csv && git ls-files | grep -q r/seed1/progress.json && ! git ls-files | grep -q r/seed1/rounds.csv'

sed 's/^Status: RUNNING/Status: DONE/' docs/gap_research.md > "$T/x"; cat "$T/x" > docs/gap_research.md
sleep 3; check "both loops end when the search is done" '! kill -0 $A 2>/dev/null && ! kill -0 $B 2>/dev/null'
check "and no longer count as alive" 'grep -q "^runner: NOT RUNNING" <<< "$(bash $G status)"'

sed 's/^Status: DONE/Status: RUNNING/' docs/gap_research.md > "$T/x"; cat "$T/x" > docs/gap_research.md
used=$(wc -l < $L/runner.starts | tr -d ' '); n=$(calls); echo "- capped" >> docs/gap_queue.md
RUNNER_CAP=$used bash $G loop runner > "$T/capped.log" 2>&1 & C=$!
sleep 4; check "at its daily cap the runner starts nothing" '[[ $(calls) == "$n" ]]'
echo stop > $L/STOP; sleep 3; check "stop ends it" '! kill -0 $C 2>/dev/null'; : > $L/STOP
bash $G loop runner > "$T/uncapped.log" 2>&1 & D=$!
sleep 4; check "with the default cap it does" '[[ $(calls) == $((n + 1)) ]]'
echo stop > $L/STOP; sleep 3
# start: a stand-in tmux records what it was asked to run
printf '#!/bin/bash\nprintf "%%s\\n" "$*" >> "%s/tmux"\n' "$T" > bin/tmux; chmod +x bin/tmux; : > "$T/tmux"
mkdir -p .venv/bin; ln -s "$(type -P true)" .venv/bin/python; echo 'echo --permission-prompts' > "$T/act"
bash $G start runner > /dev/null 2>&1; check "start runner starts the runner alone, with its cap" '[[ $(wc -l < "$T/tmux") -eq 1 ]] && grep -q "RUNNER_CAP=100 .*loop runner" "$T/tmux" && [[ ! -s $L/STOP ]]'
bash $G start > /dev/null 2>&1; check "start starts both" '[[ $(wc -l < "$T/tmux") -eq 3 ]] && grep -q "loop researcher" "$T/tmux"'
check "start refuses anything else" '! bash $G start both > /dev/null 2>&1'
kill $A $B $C $D 2>/dev/null
echo "$ok passed, $bad failed (copy left in $T)"; (( bad == 0 ))
