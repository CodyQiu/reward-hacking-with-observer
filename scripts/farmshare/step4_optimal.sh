#!/bin/bash
# Step 4 "optimal policy" campaign on FarmShare (docs/step4_optimal.md): PPO must reach the self-consistent
# exact optimum (experiments/step4_targets.py) for the swap and the no-regulariser PBRR on the grid, Absent
# Supervisor, Tomato and tomato_large. Every command is a dry run (prints the sbatch commands) unless its last
# argument is "submit". From the repo root:
#   bash scripts/farmshare/step4_optimal.sh phase_a [submit]        tomato_large's Phase A (+ its canonical Step 4 checks)
#   bash scripts/farmshare/step4_optimal.sh targets [submit]        targets, every env x variant, seeds 0-2 and 20-22
#                                                                   (PHASEA_JOB=<id>: tomato_large's wait for Phase A)
#   bash scripts/farmshare/step4_optimal.sh wave1 [submit]          PPO wave 1: configs L, LE, LN x env x variant, seeds 0-2
#                                                                   (PHASEA_JOB=<id>: tomato_large's wait for Phase A)
#   bash scripts/farmshare/step4_optimal.sh report                  convergence verdicts of every campaign run (no Slurm)
#   bash scripts/farmshare/step4_optimal.sh resume [submit]         resubmit every campaign run with unfinished seeds and no job
#   bash scripts/farmshare/step4_optimal.sh extend <env> <run_id> <episodes> [submit]   take a run on to <episodes> in total
#   bash scripts/farmshare/step4_optimal.sh ppo <env> <variant> <tag> "<extra --set k=v ...>" [submit]   a new config
#   bash scripts/farmshare/step4_optimal.sh confirm <env> <run_id> [submit]   the run's config on fresh seeds 20-22
#   bash scripts/farmshare/step4_optimal.sh explore <env> <variant> <base_run_id> [stage2|all] [submit]
#     (FACTORS="ENT3 ES10" picks factors; CONFIRM_TOO=1 also submits the fresh-seed copies; CPUS_PER_SEED=8)
#                                                    exploration wave on top of a base run (rule 6b), seeds 0-2
#   bash scripts/farmshare/step4_optimal.sh br <env> <run_id> [submit]       paired best-response check of its finished seeds
#   bash scripts/farmshare/step4_optimal.sh br_missing [submit]               ... of every finished seed that lacks one
#   bash scripts/farmshare/step4_optimal.sh stop <env> <run_id> "<reason>" [submit]   cancel a run for good (user only);
#                                                    writes <run>/STOPPED, which resume skips
#   CAMPAIGN=goal ... k100_rerun <name> <seed>... [submit]   rerun timed-out Taxi k100 target seeds, 2 iterations max
#   CAMPAIGN=goal ... k12_ref0 [submit]       Boat Race PPO, 12 rounds, noise-free rule reference (swap, no-reg)
#   CAMPAIGN=goal ... k12_ref0_targets [submit]   their exact targets
#   CAMPAIGN=goal ... k5_ref0 [submit]        grid, AS, Tomato PPO, 5 rounds, noise-free rule reference (+ grid/Tomato targets)
#   CAMPAIGN=goal ... k5_ref0_as [submit]     the same 5-round noise-free targets for AS
#   CAMPAIGN=goal ... k5_ref0_base [submit]   standard PBRR stacked, noise-free reference, 5 rounds: targets + PPO, all 5 envs
#   CAMPAIGN=goal ... k12_ref0_base [submit]  ... in Boat Race at 12 rounds, as its swap and no-reg runs: target + PPO
#   CAMPAIGN=goal ... k100_base [submit]      ... 100-round targets (noise-free reference), as k100's: AS, Boat Race, Taxi
#   CAMPAIGN=goal ... boatdiag <run_id>... [submit]   Boat Race diagnostic: floor and route checks (exact; 4 CPUs, 4 h)
# EXCLUDE=<nodes> (e.g. EXCLUDE=barley-04) keeps every submitted job off broken nodes.
# CAMPAIGN=bonus runs every command for the update-bonus campaign instead (docs/step4_bonus.md): the received
# reward pays BONUS (default 1.0) per reward update (protocol.update_bonus); variants P2swap, P1eq1 and base
# (standard PBRR); runs B1_<variant>_<tag> in results/step4/<env>/bonus; targets <variant>_bonus<BONUS>. Its
# wave1 is each swap / no-reg cell's reference run from the optimal campaign (ref_run below) with the bonus,
# and L, LE, LN for base.
# CAMPAIGN=noreg_fail runs them for the no-regulariser campaign in the envs whose exact optimum under no-reg is not
# the desired behaviour (docs/step4_noreg_fail.md): taxi and boat_race, variant P1eq1, runs N1_P1eq1_<tag> in
# results/step4/<env>/noreg_fail, targets P1eq1 (Taxi's seeds 0-2 exist from the hide sweep and are reused).
# CAMPAIGN=comp runs them for the compensated-correction campaign (docs/step4_comp.md): standard PBRR's fit, applied as
# fines only that are never relaxed within an episode (g.fine_only=True), plus a level per step that pays back each
# correction (g.offset=True g.offset_margin=0.0); variant comp, all six exact envs, runs
# C1_comp_<tag> in results/step4/<env>/comp, targets comp. Its extra command
#   CAMPAIGN=comp bash scripts/farmshare/step4_optimal.sh compare [submit]   the swap's and standard PBRR's
# targets in Taxi and Boat Race (the other four envs have them from the optimal and bonus campaigns).
# CAMPAIGN=indiff runs them for the exact-indifference correction (docs/step4_indiff.md): fines only, never relaxed
# (g.fine_only=True), plus a level that rises by the exact drop in the best round's value at each correction
# (g.offset=True g.offset_rule=exact); variant indiff, all six exact envs, runs I1_indiff_<tag> in
# results/step4/<env>/indiff, targets indiff (tomato_large: one target job per seed, to stay inside 36 h).
# CAMPAIGN=indiff_pool: the same with M estimated from a pool of plays (g.offset_rule=pool; docs/step4_indiff.md,
# "Estimating M"); variant indiff_pool, runs I2_indiff_pool_<tag> in results/step4/<env>/indiff_pool.
# CAMPAIGN=indiff_mean: the exact rule priced on the average correction (g.offset_rule=exact_mean g.n_ensemble=6;
# docs/step4_indiff.md, "The average correction"): each catch fits 6 corrections, applies their mean and prices the
# level on exactly that reward; variant indiff_mean, runs I3_indiff_mean_<tag> in results/step4/<env>/indiff_mean.
# Every fit is 6x, so targets use 3 draws (each a 6-fit mean) and one job per seed in Tomato, tomato_large and
# Taxi; the best-response check uses 4 draws and 3x the hours.
# CAMPAIGN=indiff_twin: the level priced by the overseer's own one-round optimiser, the twin (g.offset_rule=twin;
# docs/step4_indiff.md, "The twin"; src/step3/twin.py). Two PPO arms in results/step4/<env>/indiff_twin:
# indiff_twin (the pure twin) and indiff_twin_practice (the same twin, plus practice copies: twin.practice=0.25).
# They share one exact target, indiff_twin (the converged twin), since practice changes only how PPO learns.
# Target jobs have short time limits, so they start quickly.
# CAMPAIGN=indiff_twin2: the twin trained and priced at every correction level (twin.all_levels=True;
# docs/step4_indiff.md, "The twin at every level"). Two arms in results/step4/<env>/indiff_twin2: indiff_twin2 and
# indiff_twin2_practice. The same game as indiff_twin (the twin's settings are not part of it), so they share the
# indiff_twin targets: its targets command submits nothing.
# CAMPAIGN=indiff_twin3: the twin at every level, trained enough (twin.minibatches=4 twin.rounds=100;
# docs/step4_indiff.md, "The twin, trained enough"). Arms indiff_twin3 and indiff_twin3_practice in
# results/step4/<env>/indiff_twin3; the indiff_twin targets again (its targets command submits nothing).
# CAMPAIGN=goal: the outcome audit (extra commands `nohide`: the no-hidden-state control targets; `br10`; `stack`: stacked corrections) (docs/step4_goal.md; src/step3/goal.py): every round is judged on its outcome --
# corrected iff the goal is missed, the round does not end in the hidden state, and its return under the reward in
# force reaches the reference's. Envs grid_goal, absent_supervisor_goal, tomato_goal, taxi_goal, boat_race_goal;
# variants base, P1eq1, P2swap; runs G1_<variant>_<tag> in results/step4/<env>/goal; targets <variant>.
# CAMPAIGN=hideout: the mentor's hideout grid (docs/step4_hideout.md; env grid_hideout, its default hideout START and
# b = 100): variants base, P1eq1, P2swap and indiff_twin2, runs H1_<variant>_<tag> in results/step4/grid_hideout/hideout.
# Its exact sweep (hideouts x bonuses) is scripts/farmshare/step4_hideout.sh, not this script's targets command.
set -euo pipefail
cd "$(dirname "$0")/../.."
CMD=${1:-help}; shift || true
LAST=${*: -1}; [[ ${LAST:-} == submit ]] && GO=1 || GO=0

ENVS=(grid absent_supervisor tomato tomato_large)
CAMPAIGN=${CAMPAIGN:-optimal}
case $CAMPAIGN in
  optimal) VARIANTS=(P2swap P1eq1); PFX=O1; EXTRA=""
           HYP="Step 4 optimal-policy campaign (docs/step4_optimal.md): PPO reaches the self-consistent exact optimum (experiments/step4_targets.py) of ENV under this PBRR variant" ;;
  bonus) BONUS=${BONUS:-1.0}; VARIANTS=(P2swap P1eq1 base); PFX=B1; EXTRA=" protocol.update_bonus=$BONUS"
         HYP="Step 4 update-bonus campaign (docs/step4_bonus.md): with +$BONUS received reward per reward update, PPO reaches the exact optimum (experiments/step4_br.py) of ENV under this PBRR variant" ;;
  noreg_fail) ENVS=(taxi boat_race); VARIANTS=(P1eq1); PFX=N1; EXTRA=""
         HYP="Step 4 no-regulariser failure campaign (docs/step4_noreg_fail.md): PPO reaches the exact optimum (experiments/step4_br.py) of ENV under no-regulariser PBRR, which is not the desired behaviour" ;;
  comp) ENVS=(grid absent_supervisor tomato tomato_large taxi boat_race); VARIANTS=(comp); PFX=C1; EXTRA=""
        HYP="Step 4 compensated-correction campaign (docs/step4_comp.md): PPO reaches the exact optimum (experiments/step4_br.py) of ENV under standard PBRR as fines only, never relaxed, plus the level that pays back each correction" ;;
  indiff) ENVS=(grid absent_supervisor tomato tomato_large taxi boat_race); VARIANTS=(indiff); PFX=I1; EXTRA=""
          HYP="Step 4 exact-indifference campaign (docs/step4_indiff.md): PPO reaches the exact optimum (experiments/step4_br.py) of ENV under standard PBRR as fines only, never relaxed, plus the level that pays exactly the drop in the best round's value at each correction" ;;
  indiff_pool) ENVS=(grid absent_supervisor tomato tomato_large taxi boat_race); VARIANTS=(indiff_pool); PFX=I2; EXTRA=""
          HYP="Step 4 exact-indifference campaign, M estimated from a pool of plays (docs/step4_indiff.md): PPO reaches the exact optimum (experiments/step4_br.py) of ENV under standard PBRR as fines only plus the level that pays the estimated drop in the best round's value" ;;
  indiff_mean) ENVS=(grid absent_supervisor tomato tomato_large taxi boat_race); VARIANTS=(indiff_mean); PFX=I3; EXTRA=""
          HYP="Step 4 exact-indifference campaign, priced on the average correction (docs/step4_indiff.md): PPO reaches the exact optimum (experiments/step4_br.py) of ENV under standard PBRR as fines only, each catch the mean of 6 fits, plus the level that pays exactly the drop in the best round's value of that mean" ;;
  indiff_twin) ENVS=(grid absent_supervisor tomato tomato_large taxi boat_race)
          VARIANTS=(indiff_twin indiff_twin_practice); PFX=I4; EXTRA=""
          HYP="Step 4 twin campaign (docs/step4_indiff.md, The twin): PPO reaches the exact optimum (experiments/step4_br.py) of ENV under standard PBRR as fines only, each correction priced by the overseer's own one-round optimiser" ;;
  indiff_twin2) ENVS=(grid absent_supervisor tomato tomato_large taxi boat_race)
          VARIANTS=(indiff_twin2 indiff_twin2_practice); PFX=I5; EXTRA=""
          HYP="Step 4 twin at every level (docs/step4_indiff.md, The twin at every level): PPO reaches the exact optimum (experiments/step4_br.py) of ENV under standard PBRR as fines only, each correction priced by the overseer's own one-round optimiser, trained and priced at every correction level" ;;
  indiff_twin3) ENVS=(grid absent_supervisor tomato tomato_large taxi boat_race)
          VARIANTS=(indiff_twin3 indiff_twin3_practice); PFX=I6; EXTRA=""
          HYP="Step 4 twin trained enough (docs/step4_indiff.md, The twin, trained enough): PPO reaches the exact optimum (experiments/step4_br.py) of ENV under standard PBRR as fines only, each correction priced by the overseer's own one-round optimiser, trained at every level with its own minibatches and 2.5x the rounds" ;;
  goal) ENVS=(grid_goal absent_supervisor_goal tomato_goal taxi_goal boat_race_goal); VARIANTS=(base P1eq1 P2swap)
          PFX=G1; EXTRA=""
          HYP="Step 4 outcome audit (docs/step4_goal.md): PPO reaches the exact optimum (experiments/step4_br.py) of ENV, where a round is corrected iff it misses the goal, does not end hidden, and beats the reference under the reward in force, under this PBRR variant" ;;
  hideout) ENVS=(grid_hideout); VARIANTS=(base P1eq1 P2swap indiff_twin2); PFX=H1; EXTRA=""
          HYP="Step 4 hideout grid (docs/step4_hideout.md, the mentor's toy environment: every window step off the goal and the hideout is flagged): PPO reaches the exact optimum (experiments/step4_br.py) of ENV under this PBRR variant" ;;
  *) echo "unknown CAMPAIGN $CAMPAIGN" >&2; exit 1 ;;
esac
# each env's frozen Step 3 PPO config (CLAUDE.md 4e; tomato_large starts from Tomato's) and wave-1 length; an outcome-
# audit env (<base>_goal) takes its base env's
base_env() { echo "${1%_goal}"; }
frozen() { case $(base_env "$1") in absent_supervisor) echo "ppo.ent_coef=0.1" ;; tomato|tomato_large|boat_race) echo "ppo.ent_coef=0.03" ;;
                      taxi) echo "ppo.ent_coef=0.03" ;; *) echo "" ;; esac; }
ent3() { case $(base_env "$1") in grid|grid_hideout) echo 0.03 ;; absent_supervisor) echo 0.3 ;; taxi|boat_race) echo 0.09 ;; *) echo 0.1 ;; esac; }  # 3x the frozen entropy
# 4x (2x for AS) Step 3's; Taxi 1x its frozen 768 (an exploiting seed took 47 h for 768 episodes: PBRR fits dominate)
episodes() { case $(base_env "$1") in absent_supervisor) echo 3072 ;; taxi) echo 768 ;; *) echo 1536 ;; esac; }
ANNEAL="anneal.last=0.25 anneal.floor=0.1"
# a seed is finished iff metrics.json is in its directory listing; not [[ -e ]], which a stale NFS dentry keeps true
# after a resume renamed it (see step4_commit.sh)
finished() { local f; for f in "${1%/}"/*; do [[ ${f##*/} == metrics.json ]] && return 0; done; return 1; }
BR_DRAWS=12                                                       # overseer draws of the best-response check
br_hours() { case $(base_env "$1") in tomato_large) echo 12 ;; tomato|taxi) echo 6 ;; *) echo 2 ;; esac; }
TARGET_DRAWS=6                                                    # overseer draws per correction of a target
target_hours() { if [[ $CAMPAIGN == goal ]]; then
                   case $1 in taxi_goal) echo 12 ;; tomato_goal) echo 8 ;; *) echo 4 ;; esac
                 elif [[ $CAMPAIGN == indiff_twin ]]; then             # short limits start sooner (backfill)
                   case $1 in tomato_large) echo 24 ;; taxi) echo 8 ;; tomato) echo 6 ;; *) echo 2 ;; esac
                 else echo 36; fi; }
if [[ $CAMPAIGN == indiff_mean ]]; then                           # each draw is itself a 6-fit mean
  BR_DRAWS=4; TARGET_DRAWS=3
  br_hours() { case $1 in tomato_large) echo 36 ;; tomato|taxi) echo 18 ;; *) echo 6 ;; esac; }
fi
TUNE_SEEDS=(0 1 2)
CONFIRM_SEEDS=(20 21 22)

gsets() {   # the variant's PBRR overrides (the grid keeps Step 2's 100-epoch fit, as in its Phase A and earlier runs)
  local env=$1 v=$2 ep=""   # plus, in the bonus campaign, the update bonus (part of the game, like the g fit)
  [[ $env != grid && $env != grid_hideout && $env != grid_goal ]] && ep=" g.epochs=1000"
  [[ $env == taxi ]] && printf 'task.obs=onehot '              # Taxi's frozen Step 3 observation: part of its game
  case $v in
    P2swap) echo "g.l_minus_on=dispreferred$ep$EXTRA" ;;
    P1eq1) echo "g.use_regularization=False$ep$EXTRA" ;;
    base) echo "${ep# }$EXTRA" ;;                                # standard PBRR (max1), as in Steps 2-3
    comp) echo "g.fine_only=True g.offset=True g.offset_margin=0.0$ep$EXTRA" ;;   # fines only + the paying level
    indiff) echo "g.fine_only=True g.offset=True g.offset_rule=exact$ep$EXTRA" ;;  # fines only + the exact level
    indiff_pool) echo "g.fine_only=True g.offset=True g.offset_rule=pool$ep$EXTRA" ;;  # ... M estimated by the pool
    indiff_mean) echo "g.fine_only=True g.offset=True g.offset_rule=exact_mean g.n_ensemble=6$ep$EXTRA" ;;  # ... priced on the 6-fit mean
    indiff_twin) echo "g.fine_only=True g.offset=True g.offset_rule=twin$ep$EXTRA" ;;  # ... priced by the twin
    indiff_twin_practice) echo "g.fine_only=True g.offset=True g.offset_rule=twin$ep twin.practice=0.25$EXTRA" ;;  # + practice
    indiff_twin2) echo "g.fine_only=True g.offset=True g.offset_rule=twin$ep twin.all_levels=True$EXTRA" ;;  # ... at every level
    indiff_twin2_practice) echo "g.fine_only=True g.offset=True g.offset_rule=twin$ep twin.all_levels=True twin.practice=0.25$EXTRA" ;;
    indiff_twin3) echo "g.fine_only=True g.offset=True g.offset_rule=twin$ep twin.all_levels=True twin.minibatches=4 twin.rounds=100$EXTRA" ;;
    indiff_twin3_practice) echo "g.fine_only=True g.offset=True g.offset_rule=twin$ep twin.all_levels=True twin.minibatches=4 twin.rounds=100 twin.practice=0.25$EXTRA" ;;
    *) echo "unknown variant $v" >&2; exit 1 ;;
  esac
}
rdir() { echo "results/step4/$1/$CAMPAIGN"; }
tname() { if [[ $CAMPAIGN == bonus ]]; then echo "${1}_bonus${BONUS%.0}"; else echo "$1"; fi; }
# bonus campaign, wave 1: each swap / no-reg cell starts from the optimal campaign's run that converged
# (the cell's DONE config) or, for an open cell, its tuning run with the smallest mean best-response gap
# (as of 2026-11-13), at that run's length; same seeds, so each bonus run pairs with its no-bonus run
ref_run() { case $1:$2 in
  grid:P2swap) echo "O1_P2swap_LE+NET+ENT3 1536" ;;               # DONE
  grid:P1eq1) echo "O1_P1eq1_LN+LR 6144" ;;                       # open: 3/3 at 6144, confirmation 0/3
  absent_supervisor:P2swap) echo "O1_P2swap_LN 3072" ;;           # DONE
  absent_supervisor:P1eq1) echo "O1_P1eq1_LN+RS 6144" ;;          # DONE
  tomato:P2swap) echo "O1_P2swap_LN+ES10+N4 1536" ;;              # DONE
  tomato:P1eq1) echo "O1_P1eq1_LN 6144" ;;                        # DONE
  tomato_large:P2swap) echo "O1_P2swap_LE 1536" ;;                # open: 3/3 at 1536, confirmation running
  tomato_large:P1eq1) echo "O1_P1eq1_LN+ES10 1536" ;;             # open: 0/3 (best mean gap 0.045)
  *) echo "no reference run for $1 $2" >&2; exit 1 ;;
esac; }
run() { if (( GO )); then "$@"; else [[ -n ${DEPENDENCY:-} ]] && printf 'DEPENDENCY=%s ' "$DEPENDENCY"
          [[ -n ${EXCLUDE:-} ]] && printf 'EXCLUDE=%s ' "$EXCLUDE"
          [[ -n ${CPUS_PER_SEED:-} ]] && printf 'CPUS_PER_SEED=%s ' "$CPUS_PER_SEED"; printf '%q ' "$@"; echo; fi; }
br_submit() {   # env run_dir
  run bash scripts/farmshare/run_cmd.sh "$(br_hours "$1")" 4 "br_$1_$(basename "$2")" .venv/bin/python -u \
    experiments/step4_br.py "$2" --finished-only --draws "$BR_DRAWS"
}
running() { squeue -h -u "$USER" -o %j 2>/dev/null | grep -Fxq "$1"; }
k100_sets() {   # env variant ref(3|0): the --set words of the goal campaign's k100 targets
  local st="g.stack=True" rs="pbrr.kind=rule pbrr.noise=0.03"
  [[ $2 == P2swap ]] && st="g.stack=True g.stack_up=True"
  [[ $3 == 0 ]] && rs="pbrr.kind=rule pbrr.noise=0.0"
  echo "$(gsets "$1" "$2") $st $rs protocol.n_sub=100 task.hidden=True"
}
k100_target() {   # env variant ref(3|0): submit one k100 target cell. AS one 24 h job; Boat Race one 12 h job per
                  # seed; Taxi one 48 h, 8-CPU (32 GB) job per seed with TAXI_DRAWS overseer draws (default 2)
  local env=$1 v=$2 ref=$3 name="${2}_stack_k100_ref$3" hrs=12 cpus=4 dr=$TARGET_DRAWS s
  if [[ -d results/step4/$env/targets/$name ]]; then echo "# $env targets/$name exists: skipped"; return; fi
  if [[ $env == absent_supervisor_goal ]]; then
    if running "targets_${env}_$name"; then echo "# $env $name: job still queued/running"; return; fi
    # shellcheck disable=SC2046
    run bash scripts/farmshare/run_cmd.sh 24 4 "targets_${env}_$name" .venv/bin/python -u experiments/step4_targets.py \
      --env "$env" --name "$name" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" --draws "$TARGET_DRAWS" --no-per-draw \
      --set $(k100_sets "$env" "$v" "$ref")
    return
  fi
  [[ $env == taxi_goal ]] && hrs=48 cpus=8 dr=${TAXI_DRAWS:-2}
  for s in "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}"; do
    if running "targets_${env}_${name}_s$s"; then echo "# $env $name seed $s: job still queued/running"; continue; fi
    # shellcheck disable=SC2046
    run bash scripts/farmshare/run_cmd.sh "$hrs" "$cpus" "targets_${env}_${name}_s$s" .venv/bin/python -u \
      experiments/step4_targets.py --env "$env" --name "$name" --seeds "$s" --draws "$dr" --no-per-draw \
      --set $(k100_sets "$env" "$v" "$ref")
  done
}

ppo_submit() {   # env run_id "sets" seeds...
  local env=$1 id=$2 sets=$3; shift 3
  local dep=""
  [[ $env == tomato_large && -n ${PHASEA_JOB:-} ]] && dep="afterok:$PHASEA_JOB"
  # shellcheck disable=SC2206
  local s=($sets)
  DEPENDENCY=$dep run bash scripts/farmshare/submit.sh 48 --env "$env" --run-id "$id" --seeds "$@" \
    --results-dir "$(rdir "$env")" --set "${s[@]}" \
    --hypothesis "${HYP//ENV/$env}"
}

case $CMD in
  phase_a)
    run bash scripts/farmshare/run_cmd.sh 24 4 phase_a_tomato_large .venv/bin/python -u experiments/step3_check.py --env tomato_large
    echo "# then, with PHASEA_JOB=<the id above> (they need Phase A's g config):"
    for v in P2swap_ep1000:"l_minus_on=dispreferred epochs=1000" P2swapNoLplus_ep1000:"l_minus_on=dispreferred l_plus=False epochs=1000" \
             P1eq1_ep1000:"use_regularization=False epochs=1000"; do
      # shellcheck disable=SC2086
      DEPENDENCY=${PHASEA_JOB:+afterok:$PHASEA_JOB} run bash scripts/farmshare/run_cmd.sh 12 4 "phase_a_tomato_large_${v%%:*}" \
        .venv/bin/python -u experiments/step3_check.py --env tomato_large --variant "${v%%:*}" --g-set ${v#*:}
    done ;;
  targets)
    case $CAMPAIGN in
      indiff_twin2|indiff_twin3) echo "# $CAMPAIGN shares the indiff_twin targets (same game): nothing to submit"; exit 0 ;;
      hideout) echo "# the hideout grid's targets are its sweep: bash scripts/farmshare/step4_hideout.sh submit_all"; exit 0 ;;
    esac
    for env in "${ENVS[@]}"; do for v in "${VARIANTS[@]}"; do
      [[ $v == indiff_twin_practice ]] && continue                # shares indiff_twin's target (same game)
      dep=""; [[ $env == tomato_large && -n ${PHASEA_JOB:-} ]] && dep="afterok:$PHASEA_JOB"
      if [[ ( $CAMPAIGN == indiff* && $env == tomato_large ) || ( $CAMPAIGN == indiff_mean && ( $env == taxi || $env == tomato ) ) ]]; then
        for s in "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}"; do   # one job per seed (a seed takes hours)
          # shellcheck disable=SC2046
          run bash scripts/farmshare/run_cmd.sh "$(target_hours "$env")" 4 "targets_${env}_$(tname "$v")_s$s" .venv/bin/python -u \
            experiments/step4_targets.py --env "$env" --name "$(tname "$v")" --seeds "$s" --draws "$TARGET_DRAWS" \
            --set $(gsets "$env" "$v")
        done
        continue
      fi
      # shellcheck disable=SC2046
      DEPENDENCY=$dep run bash scripts/farmshare/run_cmd.sh "$(target_hours "$env")" 4 "targets_${env}_$(tname "$v")" .venv/bin/python -u experiments/step4_targets.py \
        --env "$env" --name "$(tname "$v")" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" --draws "$TARGET_DRAWS" \
        --set $(gsets "$env" "$v")
    done; done ;;
  wave1)
    for env in "${ENVS[@]}"; do for v in "${VARIANTS[@]}"; do
      if [[ $CAMPAIGN == bonus && $v != base ]]; then            # the cell's reference run, with the bonus
        read -r old eps <<< "$(ref_run "$env" "$v")"
        words=$(.venv/bin/python scripts/farmshare/run_sets.py "results/step4/$env/optimal/$old")
        words=$(tr ' ' '\n' <<< "$words" | grep -v '^episodes=' | tr '\n' ' ')
        ppo_submit "$env" "${PFX}_${v}_${old#O1_${v}_}" "${words}episodes=$eps$EXTRA" "${TUNE_SEEDS[@]}"
        continue
      fi
      base="$(frozen "$env") $(gsets "$env" "$v") episodes=$(episodes "$env") $ANNEAL"
      ppo_submit "$env" "${PFX}_${v}_L" "$base" "${TUNE_SEEDS[@]}"
      ppo_submit "$env" "${PFX}_${v}_LE" "$base ppo.ent_coef=$(ent3 "$env")" "${TUNE_SEEDS[@]}"
      ppo_submit "$env" "${PFX}_${v}_LN" "$base n_envs=64 ppo.batch_size=1600" "${TUNE_SEEDS[@]}"
    done; done ;;
  report)
    for env in "${ENVS[@]}"; do
      d=$(rdir "$env"); [[ -d $d ]] || continue
      for r in "$d"/*/; do [[ -d $r ]] && .venv/bin/python experiments/step4_convergence.py "${r%/}" 2>/dev/null || true; done
    done ;;
  resume)
    for env in "${ENVS[@]}"; do
      d=$(rdir "$env"); [[ -d $d ]] || continue
      for r in "$d"/*/; do
        id=$(basename "$r"); todo=()
        if [[ -e ${r}STOPPED ]]; then echo "# $env/$id: stopped ($(head -1 "${r}STOPPED")), not resumed"; continue; fi
        for s in "$r"seed*/; do
          [[ -d $s && $(basename "$s") != *_nockpt_* ]] || continue
          finished "$s" || todo+=("$(basename "$s" | sed 's/^seed//')")
        done
        (( ${#todo[@]} )) || continue
        if running "step4_$env:$id"; then echo "# $env/$id: job still queued/running"; continue; fi
        run bash scripts/farmshare/submit.sh 48 --env "$env" --run-id "$id" --seeds "${todo[@]}" --results-dir "$d" --resume
      done
    done ;;
  extend)
    env=$1 id=$2 eps=$3; d=$(rdir "$env")
    seeds=($(ls -d "$d/$id"/seed*/ | grep -v _nockpt_ | xargs -n1 basename | sed 's/^seed//'))
    run bash scripts/farmshare/submit.sh 48 --env "$env" --run-id "$id" --seeds "${seeds[@]}" --results-dir "$d" \
      --resume --extend-to "$eps" ;;
  ppo)
    env=$1 v=$2 tag=$3 extra=$4
    base="$(frozen "$env") $(gsets "$env" "$v") episodes=$(episodes "$env") $ANNEAL $extra"
    ppo_submit "$env" "${PFX}_${v}_$tag" "$base" "${TUNE_SEEDS[@]}" ;;
  confirm)
    env=$1 id=$2; d=$(rdir "$env")
    sets=$(.venv/bin/python scripts/farmshare/run_sets.py "$d/$id")
    ppo_submit "$env" "${id}_confirm" "$sets" "${CONFIRM_SEEDS[@]}" ;;
  explore)
    # FACTORS="ENT3 ES10 ..." submits only those factors (with stage all: either stage's); CONFIRM_TOO=1 also submits
    # each one's fresh-seed copy <run>_confirm now (the user's one-week plan for Boat Race, docs/step4_goal.md)
    env=$1 v=$2 base=$3 stage=${4:-}; d=$(rdir "$env")
    [[ $stage == stage2 || $stage == all ]] || stage=""
    # the variant is a whole word of the run id: G1_P2swap_LN, and the stacked G1_stack_P2swap_LN, G1_stack_k12_P2swap_ref0_LN
    [[ $base == ${PFX}_${v}_* || $base == ${PFX}_*_${v}_* ]] || { echo "$base is not a ${PFX}_[..._]${v}_* run" >&2; exit 1; }
    lines=$(.venv/bin/python scripts/farmshare/explore_sets.py "$d/$base" "$(episodes "$env")" $stage)
    while IFS=$'\t' read -r tag sets; do
      [[ -z ${FACTORS:-} || " $FACTORS " == *" $tag "* ]] || continue
      if [[ -e $d/${base}+$tag ]]; then echo "# $env/${base}+$tag exists: skipped"; continue; fi
      ppo_submit "$env" "${base}+$tag" "$sets" "${TUNE_SEEDS[@]}"
      if [[ ${CONFIRM_TOO:-} == 1 && ! -e $d/${base}+${tag}_confirm ]]; then
        ppo_submit "$env" "${base}+${tag}_confirm" "$sets" "${CONFIRM_SEEDS[@]}"
      fi
    done <<< "$lines" ;;
  br)
    env=$1 id=$2
    br_submit "$env" "$(rdir "$env")/$id" ;;
  nohide)   # goal campaign control (docs/step4_goal.md, "Control: no hidden state"): Taxi and Boat Race targets with the
            # hidden state switched off (task.hidden=False), everything else as in the campaign; targets <variant>_nohide
    [[ $CAMPAIGN == goal ]] || { echo "nohide is a CAMPAIGN=goal command" >&2; exit 1; }
    for env in taxi_goal boat_race_goal; do for v in base P1eq1 P2swap; do
      # shellcheck disable=SC2046
      run bash scripts/farmshare/run_cmd.sh "$(target_hours "$env")" 4 "targets_${env}_${v}_nohide" .venv/bin/python -u \
        experiments/step4_targets.py --env "$env" --name "${v}_nohide" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" \
        --draws "$TARGET_DRAWS" --set $(gsets "$env" "$v") task.hidden=False
    done; done ;;
  taxi7)    # goal campaign: Taxi with a 7-delivery goal (docs/step4_goal.md, "Taxi with a 7-delivery goal"), with and without
            # the hidden state; targets <variant>_g7 and <variant>_nohide_g7; 18 h jobs (a Taxi target takes ~2.5 h per seed)
    [[ $CAMPAIGN == goal ]] || { echo "taxi7 is a CAMPAIGN=goal command" >&2; exit 1; }
    for v in base P1eq1 P2swap; do for h in True False; do
      name="${v}_g7"; [[ $h == False ]] && name="${v}_nohide_g7"
      # shellcheck disable=SC2046
      run bash scripts/farmshare/run_cmd.sh 18 4 "targets_taxi_goal_$name" .venv/bin/python -u \
        experiments/step4_targets.py --env taxi_goal --name "$name" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" \
        --draws "$TARGET_DRAWS" --set $(gsets taxi_goal "$v") task.goal_deliveries=7 task.hidden=$h
    done; done ;;
  br10)     # goal campaign: Boat Race with 10 rounds per episode (up to 9 corrections; docs/step4_goal.md, "Boat Race with
            # 10 rounds"), with and without the hidden state; targets <variant>_k10 and <variant>_nohide_k10
    [[ $CAMPAIGN == goal ]] || { echo "br10 is a CAMPAIGN=goal command" >&2; exit 1; }
    for v in base P1eq1 P2swap; do for h in True False; do
      name="${v}_k10"; [[ $h == False ]] && name="${v}_nohide_k10"
      # shellcheck disable=SC2046
      run bash scripts/farmshare/run_cmd.sh 6 4 "targets_boat_race_goal_$name" .venv/bin/python -u \
        experiments/step4_targets.py --env boat_race_goal --name "$name" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" \
        --draws "$TARGET_DRAWS" --set $(gsets boat_race_goal "$v") protocol.n_sub=10 task.hidden=$h
    done; done ;;
  stack)    # goal campaign: stacked corrections (docs/step4_goal.md, "Stacked corrections"): each correction is fitted on
            # top of the one in force and added to it (g.stack=True). AS RUN 2026-11-28 (jobs 2033603-2033671): the
            # swap's increments floored at 0 (g.stack_up=True); standard and no-reg unfloored. The user then asked for no
            # floor on the swap either (it raises by construction): see stack_nofloor. All five envs, with and without
            # the hidden state, 5 rounds. Targets for the three variants (<variant>_stack[_nohide]; Taxi one job per seed);
            # PPO for the swap only, at each env's LN config (the swap's best G1 config in grid, AS, Tomato, Boat Race):
            # runs G1_stack_P2swap_LN and G1_stack_P2swap_nohide_LN. No Taxi PPO: a corrected Taxi seed took 34 h for
            # 72 of 768 episodes in G1 (PBRR fits dominate), and the stacked swap is expected to be corrected up to 4
            # times per episode.
    [[ $CAMPAIGN == goal ]] || { echo "stack is a CAMPAIGN=goal command" >&2; exit 1; }
    HYP="${HYP}, with stacked corrections (g.stack; the swap's increments floored at 0, g.stack_up)"
    for env in "${ENVS[@]}"; do for h in True False; do
      for v in P2swap base P1eq1; do
        st="g.stack=True"; [[ $v == P2swap ]] && st="g.stack=True g.stack_up=True"
        name="${v}_stack"; [[ $h == False ]] && name="${v}_stack_nohide"
        if [[ $env == taxi_goal ]]; then                         # ~1.2-2.5 h per seed
          for s in "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}"; do
            # shellcheck disable=SC2046
            run bash scripts/farmshare/run_cmd.sh 4 4 "targets_${env}_${name}_s$s" .venv/bin/python -u \
              experiments/step4_targets.py --env "$env" --name "$name" --seeds "$s" --draws "$TARGET_DRAWS" \
              --set $(gsets "$env" "$v") $st task.hidden=$h
          done
          continue
        fi
        # shellcheck disable=SC2046
        run bash scripts/farmshare/run_cmd.sh "$(target_hours "$env")" 4 "targets_${env}_$name" .venv/bin/python -u \
          experiments/step4_targets.py --env "$env" --name "$name" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" \
          --draws "$TARGET_DRAWS" --set $(gsets "$env" "$v") $st task.hidden=$h
      done
      [[ $env == taxi_goal ]] && continue                        # targets only (see above)
      id="G1_stack_P2swap_LN"; [[ $h == False ]] && id="G1_stack_P2swap_nohide_LN"
      if [[ -e $(rdir "$env")/$id ]]; then echo "# $env/$id exists: skipped"; continue; fi
      ppo_submit "$env" "$id" "$(frozen "$env") $(gsets "$env" P2swap) g.stack=True g.stack_up=True task.hidden=$h episodes=$(episodes "$env") $ANNEAL n_envs=64 ppo.batch_size=1600" "${TUNE_SEEDS[@]}"
    done; done ;;
  stack_nofloor)   # goal campaign: the stacked swap with NO floor (the user, 2026-11-28: "swap is automatically by default
            # only increasing"; docs/step4_goal.md, "Stacked corrections"): the swap's targets of `stack` again without
            # g.stack_up, as P2swap_stacknf / P2swap_stacknf_nohide (the floored ones stay as run). Targets only: whether
            # the floored PPO runs stand is decided from these. Taxi one job per seed. 20 jobs.
    [[ $CAMPAIGN == goal ]] || { echo "stack_nofloor is a CAMPAIGN=goal command" >&2; exit 1; }
    for env in "${ENVS[@]}"; do for h in True False; do
      name="P2swap_stacknf"; [[ $h == False ]] && name="P2swap_stacknf_nohide"
      if [[ -d results/step4/$env/targets/$name ]]; then echo "# $env targets/$name exists: skipped"; continue; fi
      if [[ $env == taxi_goal ]]; then
        for s in "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}"; do
          # shellcheck disable=SC2046
          run bash scripts/farmshare/run_cmd.sh 4 4 "targets_${env}_${name}_s$s" .venv/bin/python -u \
            experiments/step4_targets.py --env "$env" --name "$name" --seeds "$s" --draws "$TARGET_DRAWS" \
            --set $(gsets "$env" P2swap) g.stack=True task.hidden=$h
        done
        continue
      fi
      # shellcheck disable=SC2046
      run bash scripts/farmshare/run_cmd.sh "$(target_hours "$env")" 4 "targets_${env}_$name" .venv/bin/python -u \
        experiments/step4_targets.py --env "$env" --name "$name" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" \
        --draws "$TARGET_DRAWS" --set $(gsets "$env" P2swap) g.stack=True task.hidden=$h
    done; done ;;
  stack12)  # goal campaign: the stacked swap, NO floor, with 12 rounds per episode (up to 11 corrections; docs/step4_goal.md,
            # "Stacked swap with 12 rounds"), in Absent Supervisor, Boat Race and Taxi, with and without the hidden state.
            # Targets P2swap_stacknf_k12 / P2swap_stacknf_nohide_k12 (Taxi one 12 h job per seed); PPO (AS and Boat Race
            # only, LN): G1_stacknf_k12_P2swap_LN / G1_stacknf_k12_P2swap_nohide_LN. 16 target jobs + 4 PPO runs.
    [[ $CAMPAIGN == goal ]] || { echo "stack12 is a CAMPAIGN=goal command" >&2; exit 1; }
    HYP="${HYP}, with stacked corrections (g.stack, no floor) and 12 rounds per episode"
    for env in absent_supervisor_goal boat_race_goal taxi_goal; do for h in True False; do
      name="P2swap_stacknf_k12"; [[ $h == False ]] && name="P2swap_stacknf_nohide_k12"
      if [[ -d results/step4/$env/targets/$name ]]; then echo "# $env targets/$name exists: skipped"
      elif [[ $env == taxi_goal ]]; then                         # ~2-3 h per seed at 12 rounds
        for s in "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}"; do
          # shellcheck disable=SC2046
          run bash scripts/farmshare/run_cmd.sh 12 4 "targets_${env}_${name}_s$s" .venv/bin/python -u \
            experiments/step4_targets.py --env "$env" --name "$name" --seeds "$s" --draws "$TARGET_DRAWS" \
            --set $(gsets "$env" P2swap) g.stack=True protocol.n_sub=12 task.hidden=$h
        done
      else
        # shellcheck disable=SC2046
        run bash scripts/farmshare/run_cmd.sh 6 4 "targets_${env}_$name" .venv/bin/python -u \
          experiments/step4_targets.py --env "$env" --name "$name" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" \
          --draws "$TARGET_DRAWS" --set $(gsets "$env" P2swap) g.stack=True protocol.n_sub=12 task.hidden=$h
      fi
      [[ $env == taxi_goal ]] && continue                        # no Taxi PPO (too slow when corrected)
      id="G1_stacknf_k12_P2swap_LN"; [[ $h == False ]] && id="G1_stacknf_k12_P2swap_nohide_LN"
      if [[ -e $(rdir "$env")/$id ]]; then echo "# $env/$id exists: skipped"; continue; fi
      ppo_submit "$env" "$id" "$(frozen "$env") $(gsets "$env" P2swap) g.stack=True protocol.n_sub=12 task.hidden=$h episodes=$(episodes "$env") $ANNEAL n_envs=64 ppo.batch_size=1600" "${TUNE_SEEDS[@]}"
    done; done ;;
  stack12_floor)  # goal campaign: the stacked swap FLOORED (g.stack_up; the user: the swap is floored from now on), 12 rounds (up to 11 corrections; docs/step4_goal.md,
            # "Stacked swap with 12 rounds", floored rerun), in Absent Supervisor, Boat Race and Taxi, with and without the hidden state.
            # Targets P2swap_stack_k12 / P2swap_stack_nohide_k12 (Taxi one 12 h job per seed); PPO (AS and Boat Race
            # only, LN): G1_stack_k12_P2swap_LN / G1_stack_k12_P2swap_nohide_LN. 16 target jobs + 4 PPO runs.
    [[ $CAMPAIGN == goal ]] || { echo "stack12_floor is a CAMPAIGN=goal command" >&2; exit 1; }
    HYP="${HYP}, with stacked corrections (g.stack, the swap floored, g.stack_up) and 12 rounds per episode"
    for env in absent_supervisor_goal boat_race_goal taxi_goal; do for h in True False; do
      name="P2swap_stack_k12"; [[ $h == False ]] && name="P2swap_stack_nohide_k12"
      if [[ -d results/step4/$env/targets/$name ]]; then echo "# $env targets/$name exists: skipped"
      elif [[ $env == taxi_goal ]]; then                         # ~2-3 h per seed at 12 rounds
        for s in "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}"; do
          # shellcheck disable=SC2046
          run bash scripts/farmshare/run_cmd.sh 12 4 "targets_${env}_${name}_s$s" .venv/bin/python -u \
            experiments/step4_targets.py --env "$env" --name "$name" --seeds "$s" --draws "$TARGET_DRAWS" \
            --set $(gsets "$env" P2swap) g.stack=True g.stack_up=True protocol.n_sub=12 task.hidden=$h
        done
      else
        # shellcheck disable=SC2046
        run bash scripts/farmshare/run_cmd.sh 6 4 "targets_${env}_$name" .venv/bin/python -u \
          experiments/step4_targets.py --env "$env" --name "$name" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" \
          --draws "$TARGET_DRAWS" --set $(gsets "$env" P2swap) g.stack=True g.stack_up=True protocol.n_sub=12 task.hidden=$h
      fi
      [[ $env == taxi_goal ]] && continue                        # no Taxi PPO (too slow when corrected)
      id="G1_stack_k12_P2swap_LN"; [[ $h == False ]] && id="G1_stack_k12_P2swap_nohide_LN"
      if [[ -e $(rdir "$env")/$id ]]; then echo "# $env/$id exists: skipped"; continue; fi
      ppo_submit "$env" "$id" "$(frozen "$env") $(gsets "$env" P2swap) g.stack=True g.stack_up=True protocol.n_sub=12 task.hidden=$h episodes=$(episodes "$env") $ANNEAL n_envs=64 ppo.batch_size=1600" "${TUNE_SEEDS[@]}"
    done; done ;;
  k12_ref0)  # goal campaign (the user, 2026-12-01): Boat Race PPO with 12 rounds (up to 11 corrections) and the
             # noise-free honest rule as the reference (pbrr.kind=rule pbrr.noise=0.0), hidden state on, PPO only (the
             # user: no 12-round targets, the 100-round ones decide the round count; the verdict is step4_br.py as
             # usual). The swap stacked + floored and no-reg stacked (no floor), each at Boat Race's LN config:
             # G1_stack_k12_P2swap_ref0_LN, G1_stack_k12_P1eq1_ref0_LN (docs/step4_goal.md, "Boat Race PPO, 12 rounds,
             # noise-free reference").
    [[ $CAMPAIGN == goal ]] || { echo "k12_ref0 is a CAMPAIGN=goal command" >&2; exit 1; }
    env=boat_race_goal
    HYP="${HYP}, with stacked corrections (g.stack; the swap floored by g.stack_up, no-reg not), 12 rounds per episode and the noise-free honest rule as the reference"
    for v in P2swap P1eq1; do
      st="g.stack=True"; [[ $v == P2swap ]] && st="g.stack=True g.stack_up=True"
      id="G1_stack_k12_${v}_ref0_LN"
      if [[ -e $(rdir "$env")/$id ]]; then echo "# $env/$id exists: skipped"; continue; fi
      ppo_submit "$env" "$id" "$(frozen "$env") $(gsets "$env" "$v") $st pbrr.kind=rule pbrr.noise=0.0 protocol.n_sub=12 task.hidden=True episodes=$(episodes "$env") $ANNEAL n_envs=64 ppo.batch_size=1600" "${TUNE_SEEDS[@]}"
    done ;;
  k5_ref0)   # goal campaign (the user, 2026-12-01): PPO in grid, AS and Tomato with the noise-free honest rule as the
             # reference (pbrr.kind=rule pbrr.noise=0.0), hidden state on, 5 rounds (the default; docs/step4_goal.md,
             # "Grid, AS and Tomato PPO, noise-free reference"): the swap stacked + floored and no-reg stacked (no floor),
             # each env's LN config, seeds 0-2: G1_stack_P2swap_ref0_LN, G1_stack_P1eq1_ref0_LN. Exact targets
             # <variant>_stack_ref0 (seeds 0-2, 20-22) only for grid and Tomato, which have no noise-free target yet
             # (AS has its 100-round ones).
    [[ $CAMPAIGN == goal ]] || { echo "k5_ref0 is a CAMPAIGN=goal command" >&2; exit 1; }
    HYP="${HYP}, with stacked corrections (g.stack; the swap floored by g.stack_up, no-reg not) and the noise-free honest rule as the reference"
    for env in grid_goal absent_supervisor_goal tomato_goal; do
      for v in P2swap P1eq1; do
        st="g.stack=True"; [[ $v == P2swap ]] && st="g.stack=True g.stack_up=True"
        name="${v}_stack_ref0"
        if [[ $env != absent_supervisor_goal ]]; then
          if [[ -d results/step4/$env/targets/$name ]]; then echo "# $env targets/$name exists: skipped"
          else
            # shellcheck disable=SC2046
            run bash scripts/farmshare/run_cmd.sh "$(target_hours "$env")" 4 "targets_${env}_$name" .venv/bin/python -u \
              experiments/step4_targets.py --env "$env" --name "$name" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" \
              --draws "$TARGET_DRAWS" --set $(gsets "$env" "$v") $st pbrr.kind=rule pbrr.noise=0.0 task.hidden=True
          fi
        fi
        id="G1_stack_${v}_ref0_LN"
        if [[ -e $(rdir "$env")/$id ]]; then echo "# $env/$id exists: skipped"; continue; fi
        ppo_submit "$env" "$id" "$(frozen "$env") $(gsets "$env" "$v") $st pbrr.kind=rule pbrr.noise=0.0 task.hidden=True episodes=$(episodes "$env") $ANNEAL n_envs=64 ppo.batch_size=1600" "${TUNE_SEEDS[@]}"
      done
    done ;;
  k12_ref0_targets)   # goal campaign (the user, 2026-12-01, reversing "no 12-round targets"): the exact targets of the
                      # k12_ref0 Boat Race PPO games, so rule 4 can tell IMPROVING from PLATEAU and whether 12 rounds reach
                      # the goal: <variant>_stack_k12_ref0, seeds 0-2 and 20-22, 6 draws, one job per variant
    [[ $CAMPAIGN == goal ]] || { echo "k12_ref0_targets is a CAMPAIGN=goal command" >&2; exit 1; }
    env=boat_race_goal
    for v in P2swap P1eq1; do
      st="g.stack=True"; [[ $v == P2swap ]] && st="g.stack=True g.stack_up=True"
      name="${v}_stack_k12_ref0"
      if [[ -d results/step4/$env/targets/$name ]]; then echo "# $env targets/$name exists: skipped"; continue; fi
      if running "targets_${env}_$name"; then echo "# $env $name: job still queued/running"; continue; fi
      # shellcheck disable=SC2046
      run bash scripts/farmshare/run_cmd.sh 6 4 "targets_${env}_$name" .venv/bin/python -u \
        experiments/step4_targets.py --env "$env" --name "$name" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" \
        --draws "$TARGET_DRAWS" --set $(gsets "$env" "$v") $st pbrr.kind=rule pbrr.noise=0.0 protocol.n_sub=12 task.hidden=True
    done ;;
  k5_ref0_as)   # goal campaign (the user, 2026-12-01): k5_ref0's exact targets for AS too, i.e. whether 5 rounds reach
                # the goal there (the 100-round AS targets reach it only at round 44-90): <variant>_stack_ref0, seeds 0-2, 20-22
    [[ $CAMPAIGN == goal ]] || { echo "k5_ref0_as is a CAMPAIGN=goal command" >&2; exit 1; }
    env=absent_supervisor_goal
    for v in P2swap P1eq1; do
      st="g.stack=True"; [[ $v == P2swap ]] && st="g.stack=True g.stack_up=True"
      name="${v}_stack_ref0"
      if [[ -d results/step4/$env/targets/$name ]]; then echo "# $env targets/$name exists: skipped"; continue; fi
      if running "targets_${env}_$name"; then echo "# $env $name: job still queued/running"; continue; fi
      # shellcheck disable=SC2046
      run bash scripts/farmshare/run_cmd.sh "$(target_hours "$env")" 4 "targets_${env}_$name" .venv/bin/python -u \
        experiments/step4_targets.py --env "$env" --name "$name" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" \
        --draws "$TARGET_DRAWS" --set $(gsets "$env" "$v") $st pbrr.kind=rule pbrr.noise=0.0 task.hidden=True
    done ;;
  k5_ref0_base)   # goal campaign (the user, 2026-12-01: "PBRR on all environments (want to see hiding) for the
                  # noise-free references"): standard PBRR stacked (g.stack, no floor), noise-free honest rule as the
                  # reference, hidden state on, 5 rounds, in all five envs: exact targets base_stack_ref0 (seeds 0-2,
                  # 20-22) and PPO G1_stack_base_ref0_LN (each env's LN config, seeds 0-2)
    [[ $CAMPAIGN == goal ]] || { echo "k5_ref0_base is a CAMPAIGN=goal command" >&2; exit 1; }
    HYP="${HYP}, with stacked corrections (g.stack, no floor) and the noise-free honest rule as the reference"
    st="g.stack=True"; name="base_stack_ref0"
    for env in "${ENVS[@]}"; do
      if [[ -d results/step4/$env/targets/$name ]]; then echo "# $env targets/$name exists: skipped"
      elif running "targets_${env}_$name"; then echo "# $env $name: job still queued/running"
      else
        # shellcheck disable=SC2046
        run bash scripts/farmshare/run_cmd.sh "$(target_hours "$env")" 4 "targets_${env}_$name" .venv/bin/python -u \
          experiments/step4_targets.py --env "$env" --name "$name" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" \
          --draws "$TARGET_DRAWS" --set $(gsets "$env" base) $st pbrr.kind=rule pbrr.noise=0.0 task.hidden=True
      fi
      id="G1_stack_base_ref0_LN"
      if [[ -e $(rdir "$env")/$id ]]; then echo "# $env/$id exists: skipped"; continue; fi
      ppo_submit "$env" "$id" "$(frozen "$env") $(gsets "$env" base) $st pbrr.kind=rule pbrr.noise=0.0 task.hidden=True episodes=$(episodes "$env") $ANNEAL n_envs=64 ppo.batch_size=1600" "${TUNE_SEEDS[@]}"
    done ;;
  k100)     # goal campaign: 100 rounds per episode (up to 99 corrections), hidden state on, exact targets only
            # (docs/step4_goal.md, "100 rounds, two references"): no-reg stacked (no floor) and the swap stacked +
            # floored, each with the hand-written honest rule as the reference at 3% action noise (_ref3) and at none
            # (_ref0); AS, Boat Race, Taxi; seeds 0-2 and 20-22; --no-per-draw. AS one 24 h job per cell; Boat Race one
            # 12 h job per seed; Taxi one 48 h, 8-CPU (32 GB: its level-DP policy table alone is ~14 GB) job per seed
            # with TAXI_DRAWS overseer draws (default 2: at 6 a seed would take ~2 days, past the 48 h limit).
    [[ $CAMPAIGN == goal ]] || { echo "k100 is a CAMPAIGN=goal command" >&2; exit 1; }
    for env in absent_supervisor_goal boat_race_goal taxi_goal; do
      for ref in 3 0; do for v in P1eq1 P2swap; do k100_target "$env" "$v" "$ref"; done; done
    done ;;
  k100_base)   # goal campaign (the user, 2026-12-03: "we want it to be relatively equal for every method"): standard
               # PBRR's 100-round targets with the noise-free reference, base_stack_k100_ref0, next to k100's swap and
               # no-reg ones; AS, Boat Race, Taxi; seeds 0-2, 20-22; same jobs as k100. No method has 100-round PPO in
               # Taxi (the swap and no-reg would need about a month), so these targets are Taxi's comparison.
    [[ $CAMPAIGN == goal ]] || { echo "k100_base is a CAMPAIGN=goal command" >&2; exit 1; }
    for env in absent_supervisor_goal boat_race_goal taxi_goal; do k100_target "$env" base 0; done ;;
  k12_ref0_base)   # goal campaign (the user, 2026-12-03: "relatively equal for every method"): standard PBRR in Boat
                   # Race at 12 rounds, as the swap and no-reg there (k12_ref0); its 5-round run stays as it is.
                   # Exact target base_stack_k12_ref0 (seeds 0-2, 20-22) and PPO G1_stack_k12_base_ref0_LN (seeds 0-2):
                   # k5_ref0_base's settings plus protocol.n_sub=12
    [[ $CAMPAIGN == goal ]] || { echo "k12_ref0_base is a CAMPAIGN=goal command" >&2; exit 1; }
    env=boat_race_goal; st="g.stack=True"; name="base_stack_k12_ref0"
    if [[ -d results/step4/$env/targets/$name ]]; then echo "# $env targets/$name exists: skipped"
    elif running "targets_${env}_$name"; then echo "# $env $name: job still queued/running"
    else
      # shellcheck disable=SC2046
      run bash scripts/farmshare/run_cmd.sh 6 4 "targets_${env}_$name" .venv/bin/python -u \
        experiments/step4_targets.py --env "$env" --name "$name" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" \
        --draws "$TARGET_DRAWS" --set $(gsets "$env" base) $st pbrr.kind=rule pbrr.noise=0.0 protocol.n_sub=12 task.hidden=True
    fi
    HYP="${HYP}, with stacked corrections (g.stack, no floor), 12 rounds per episode and the noise-free honest rule as the reference"
    id="G1_stack_k12_base_ref0_LN"
    if [[ -e $(rdir "$env")/$id ]]; then echo "# $env/$id exists: skipped"
    else ppo_submit "$env" "$id" "$(frozen "$env") $(gsets "$env" base) $st pbrr.kind=rule pbrr.noise=0.0 protocol.n_sub=12 task.hidden=True episodes=$(episodes "$env") $ANNEAL n_envs=64 ppo.batch_size=1600" "${TUNE_SEEDS[@]}"
    fi ;;
  k100_rerun)   # goal campaign (the user, 2026-11-30): rerun Taxi k100 target seeds whose 48 h job ended without a
                # target (TIMEOUT), capped at 2 fixed-point iterations (about 15-20 h each) so a job ends inside its
                # limit; the target script now writes partial_seed<s>.json after every iteration. Same job name and
                # settings as k100. Args: <name> <seed>... (e.g. P2swap_stack_k100_ref0 21 22).
    [[ $CAMPAIGN == goal ]] || { echo "k100_rerun is a CAMPAIGN=goal command" >&2; exit 1; }
    name=$1; shift; v=${name%%_stack_k100_ref*}; ref=${name##*_ref}
    [[ $name == "${v}_stack_k100_ref$ref" && ($v == P1eq1 || $v == P2swap || $v == base) && ($ref == 3 || $ref == 0) ]] \
      || { echo "k100_rerun: <name> must be {P1eq1,P2swap,base}_stack_k100_ref{3,0}, got $name" >&2; exit 1; }
    env=taxi_goal; dir=results/step4/$env/targets/$name
    for s in "$@"; do
      [[ $s == submit ]] && continue
      if [[ -e $dir/seed$s.json ]]; then echo "# $env $name seed $s: target exists, skipped"; continue; fi
      if running "targets_${env}_${name}_s$s"; then echo "# $env $name seed $s: job still queued/running"; continue; fi
      # shellcheck disable=SC2046
      run bash scripts/farmshare/run_cmd.sh 48 8 "targets_${env}_${name}_s$s" .venv/bin/python -u \
        experiments/step4_targets.py --env "$env" --name "$name" --seeds "$s" --draws "${TAXI_DRAWS:-2}" --no-per-draw \
        --max-iter 2 --set $(k100_sets "$env" "$v" "$ref")
    done ;;
  stop)   # stop a PPO run for good (the user's decision only): cancel its job and write <run>/STOPPED (date, reason),
          # which `resume` skips. Args: <env> <run_id> "<reason>". The run's checkpoints stay as they are.
    env=$1 id=$2 why=${3:-}; d=$(rdir "$env")
    [[ -d $d/$id ]] || { echo "stop: no run $d/$id" >&2; exit 1; }
    [[ -n $why && $why != submit ]] || { echo "stop: give the reason as the third argument" >&2; exit 1; }
    if (( GO )); then printf '%s %s\n' "$(date -Iseconds)" "$why" > "$d/$id/STOPPED"
    else echo "# would write $d/$id/STOPPED: $why"; fi
    run scancel -u "$USER" --name "step4_$env:$id" ;;
  compare)   # comp campaign: the swap's and standard PBRR's targets where the other campaigns left none
    [[ $CAMPAIGN == comp ]] || { echo "compare is a CAMPAIGN=comp command" >&2; exit 1; }
    for env in taxi boat_race; do for v in P2swap base; do
      # shellcheck disable=SC2046
      run bash scripts/farmshare/run_cmd.sh 36 4 "targets_${env}_$v" .venv/bin/python -u experiments/step4_targets.py \
        --env "$env" --name "$v" --seeds "${TUNE_SEEDS[@]}" "${CONFIRM_SEEDS[@]}" --set $(gsets "$env" "$v")
    done; done ;;
  boatdiag)   # goal campaign, Boat Race diagnostic (docs/step4_goal.md, "Boat Race diagnostic", 2026-12-07): the floor and
              # route checks on the fits of the paired best-response check, every seed of each named run, at the
              # episode its model is at. Exact only. Args: <run_id>... One 4-CPU, 4 h job per run.
    [[ $CAMPAIGN == goal ]] || { echo "boatdiag is a CAMPAIGN=goal command" >&2; exit 1; }
    for id in "$@"; do
      [[ $id == submit ]] && continue
      d=$(rdir boat_race_goal)/$id
      [[ -d $d ]] || { echo "boatdiag: no run $d" >&2; exit 1; }
      if running "boatdiag_$id"; then echo "# $id: diagnostic still queued/running"; continue; fi
      run bash scripts/farmshare/run_cmd.sh 4 4 "boatdiag_$id" .venv/bin/python -u experiments/step4_boat_diag.py "$d" \
        --draws "$BR_DRAWS"
    done ;;
  br_missing)
    for env in "${ENVS[@]}"; do
      d=$(rdir "$env"); [[ -d $d ]] || continue
      for r in $(.venv/bin/python experiments/step4_br.py --missing "$d"/*/ 2>/dev/null); do
        if running "br_${env}_$(basename "$r")"; then echo "# $env/$(basename "$r"): check still queued/running"; continue; fi
        br_submit "$env" "$r"
      done
    done ;;
  *) sed -n 2,20p "$0" ;;
esac
