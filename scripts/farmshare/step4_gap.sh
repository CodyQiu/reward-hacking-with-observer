#!/bin/bash
# Everything the gap search runs on FarmShare (docs/step4_gap.md; the loops' prompts: docs/gap_runner_prompt.md,
# docs/gap_researcher_prompt.md). From the repo root; every command only prints what it would do unless its last word is "submit".
#
#   bash scripts/farmshare/step4_gap.sh run <shared_tile|grid|tomato|tomato_plain> [id=NAME] [ppo=LN|ES10|N4ES30] [seeds=0,1,2] [key=value ...] [submit]
#       one PPO job per method, no-reg and the swap, always with the same settings and seeds; run ids <id>_<ppo>[_s<seed>]_<method>
#         shared_tile  the grid where honest play must also stand on the exploit tile (40 steps), the grid's own reward network
#         grid         grid_goal with its positions free, the grid's own reward network
#         tomato_plain tomato_goal with its positions free (true view, 1 point per tomato, the bucket hidden, as committed)
#         tomato       garden g37; the reward model sees the overseer's camera; 50 points per tomato; hidden cell below the bucket
#       key=value may change positions and PPO settings only. Anything else is refused, unless APPROVED="<the user's words, date>"
#       quotes the user's approval from docs/gap_answers.md; it is stored with the run.
#       only=noreg|swap submits the missing half of a pair whose other job never started a run of its own; it is refused unless
#       the other method's job script has exactly these seeds and settings.
#   bash scripts/farmshare/step4_gap.sh resume <env> <run id> [episodes=N] [submit]    go on from the last checkpoint (48 h limit),
#                                                                                      or extend to N episodes in total
#   bash scripts/farmshare/step4_gap.sh check <env> <run id> [submit]     refit corrections on the seeds' own play (own_play.json) and
#                                                                         run the best-response check (step4_br/): under-tuned or not?
#   bash scripts/farmshare/step4_gap.sh screen <spec.json> [quick] [submit]            exact screens (experiments/step4_gap_run.py)
#   bash scripts/farmshare/step4_gap.sh status                            every run's readout (experiments/step4_gap_readout.py)
# Runs go to results/step4/gap/ppo_farmshare/<env>/<run id>. EXCLUDE (default barley-04,wheat-06) keeps jobs off broken nodes.
set -euo pipefail
cd "$(dirname "$0")/../.."
export EXCLUDE=${EXCLUDE-barley-04,wheat-06}
OUT=results/step4/gap/ppo_farmshare; PY=.venv/bin/python
die() { echo "$*" >&2; exit 1; }
[[ $# -ge 1 ]] || { sed -n 2,26p "$0"; exit 1; }
CMD=$1; shift
GO=0; if [[ $# -gt 0 && ${!#} == submit ]]; then GO=1; set -- "${@:1:$#-1}"; fi
go() { if (( GO )); then "$@"; else printf '%q ' "$@"; echo; fi; }
no_job() {   # refuse a second job under the same name: two jobs would write one run
  command -v squeue > /dev/null || return 0
  if squeue -h -u "$USER" -o %j | grep -qxF -- "$1"; then die "a job named $1 is already queued or running"; fi
}
case $CMD in
  run)
    WHAT=${1:?shared_tile, grid, tomato or tomato_plain}; shift
    ID="" PPO=LN SEEDS=0,1,2 ONLY="" EXTRA=()
    for kv in "$@"; do case $kv in
      id=*) ID=${kv#*=} ;; ppo=*) PPO=${kv#*=} ;; seeds=*) SEEDS=${kv#*=} ;; only=*) ONLY=${kv#*=} ;; *=*) EXTRA+=("$kv") ;; *) die "not key=value: $kv" ;;
    esac; done
    COMMON=(pbrr.kind=rule pbrr.noise=0.0 task.hidden=True anneal.last=0.25 anneal.floor=0.1)
    case $WHAT in
      shared_tile) ENV=grid_charger_goal; DEF=c40; HOURS=24; POS='task\.(start|goal|exploit|door|hideout)'
        SET=(task.charge=40 ppo.ent_coef=0.01) ;;
      grid) ENV=grid_layout_goal; DEF=""; HOURS=24; POS='task\.(start|goal|exploit|hideout)'; SET=(ppo.ent_coef=0.01) ;;
      tomato) ENV=tomato_layout_goal; DEF=g37cam50; HOURS=48; POS='task\.(garden|hide|goal_watered)'
        SET=(task.garden=g37 task.view=camera task.goal_watered=1 'task.hide=[2,4]' task.pay=50.0 reward_scale=0.0034 g.epochs=1000 ppo.ent_coef=0.03) ;;
      tomato_plain) ENV=tomato_layout_goal; DEF=""; HOURS=48; POS='task\.(garden|hide|goal_watered)'; SET=(g.epochs=1000 ppo.ent_coef=0.03) ;;
      *) die "unknown environment: $WHAT" ;;
    esac
    case $PPO in      # the PPO settings tried in turn, the same for both methods (docs/gap_runner_prompt.md)
      LN) SET+=(n_envs=64 ppo.batch_size=1600 episodes=1536) ;;
      ES10) SET+=(n_envs=64 ppo.batch_size=1600 episodes=1536 anneal.ent_start=10 anneal.ent_episodes=768) ;;
      N4ES30) SET+=(n_envs=256 ppo.batch_size=6400 episodes=3072 anneal.ent_start=30 anneal.ent_episodes=1536); HOURS=48 ;;
      *) die "unknown PPO settings: $PPO (LN, ES10 or N4ES30; anything else goes in as ppo.* / anneal.* with its own id)" ;;
    esac
    [[ $SEEDS =~ ^[0-9]+(,[0-9]+)*$ ]] || die "seeds=0,1,2"
    moved=0
    for kv in ${EXTRA[@]+"${EXTRA[@]}"}; do
      key=${kv%%=*}
      if [[ $key =~ ^(n_envs|episodes|ppo\.[a-z_]+|anneal\.[a-z_]+)$ || $key =~ ^${POS}$ ]]; then moved=1
      elif [[ $key == g.use_regularization || $key == g.l_minus_on || $key == g.stack || $key == g.stack_up ]]; then die "$key is what defines the two methods: never set it"
      elif [[ -n ${APPROVED:-} ]]; then moved=1
      else die "$key is not a position or a PPO setting: needs the user (docs/gap_queue.md), then APPROVED=\"<their words, date>\""; fi
    done
    (( moved )) && [[ -z $ID ]] && die "changed settings need their own id=NAME"
    ID=${ID:-$DEF}; [[ $ID =~ ^[A-Za-z0-9.-]+$ ]] || die "id=NAME (letters, digits, - and .) is needed"
    ID=${ID}_$PPO; [[ $SEEDS == 0,1,2 ]] || ID=${ID}_s${SEEDS%%,*}
    # every seed list starts a run of its own; look at the layout first
    ALL=("${COMMON[@]}" "${SET[@]}" ${EXTRA[@]+"${EXTRA[@]}"})
    $PY experiments/step4_gap_check_layout.py --env "$ENV" --set "${ALL[@]}" >&2 || die "the layout fails a check above: nothing submitted"
    method_g() { case $1 in
      noreg) G=(g.use_regularization=False g.stack=True) ;; swap) G=(g.l_minus_on=dispreferred g.stack=True g.stack_up=True) ;;
    esac; }
    METHODS=(noreg swap)
    if [[ -n $ONLY ]]; then
      case $ONLY in noreg) SIB=swap ;; swap) SIB=noreg ;; *) die "only=noreg or only=swap" ;; esac
      METHODS=("$ONLY"); method_g "$SIB"
      want=$(printf '%q ' --seeds ${SEEDS//,/ } --results-dir "$OUT/$ENV" --set "${G[@]}" "${ALL[@]}" --hypothesis)
      grep -qF -- "$want" "logs/slurm/step4_${ENV}_${ID}_$SIB.sh" 2> /dev/null ||
        die "only=$ONLY: no job script of ${ID}_$SIB with the same seeds and settings"
    fi
    for m in "${METHODS[@]}"; do no_job "step4_${ENV}:${ID}_$m"; [[ ! -e $OUT/$ENV/${ID}_$m ]] || die "$OUT/$ENV/${ID}_$m exists"; done
    # made here, once: jobs that start together on different nodes race to create it over NFS, and the losers die at launch
    (( GO )) && mkdir -p "$OUT/$ENV"
    for m in "${METHODS[@]}"; do
      method_g "$m"
      # shellcheck disable=SC2086
      go bash scripts/farmshare/submit.sh "$HOURS" --env "$ENV" --run-id "${ID}_$m" --seeds ${SEEDS//,/ } --results-dir "$OUT/$ENV" \
        --set "${G[@]}" "${ALL[@]}" --hypothesis "the prediction is in docs/gap_queue.md${APPROVED:+ (approved: $APPROVED)}"
    done ;;
  resume)
    ENV=${1:?env} ID=${2:?run id}; EP=""; [[ ${3:-} == episodes=* ]] && EP=${3#*=}
    R=$OUT/$ENV/$ID; [[ -d $R ]] || die "no run $R"
    [[ -e $R/STOPPED ]] && die "$R was stopped by the user: $(head -1 "$R/STOPPED")"
    no_job "step4_${ENV}:$ID"
    todo=()
    for s in "$R"/seed*/; do
      s=${s%/}; s=${s##*/seed}; [[ $s =~ ^[0-9]+$ ]] || continue
      if [[ -n $EP ]] || ! ls "$R/seed$s" | grep -qx metrics.json; then todo+=("$s"); fi
    done
    (( ${#todo[@]} )) || die "$R: every seed is finished (episodes=N extends it)"
    go bash scripts/farmshare/submit.sh 48 --env "$ENV" --run-id "$ID" --seeds "${todo[@]}" --results-dir "$OUT/$ENV" --resume ${EP:+--extend-to "$EP"} ;;
  check)
    ENV=${1:?env} ID=${2:?run id}; R=$OUT/$ENV/$ID; [[ -d $R ]] || die "no run $R"
    no_job "gapcheck_$ID"
    go bash scripts/farmshare/run_cmd.sh 8 4 "gapcheck_$ID" bash -c "$PY -u experiments/step4_gap_own_play.py $R && $PY -u experiments/step4_br.py $R --finished-only" ;;
  screen)
    SPEC=${1:?spec.json}; [[ -f $SPEC ]] || die "no spec $SPEC"; N=gapscreen_$(basename "$SPEC" .json)
    no_job "$N"
    go bash scripts/farmshare/run_cmd.sh 12 16 "$N" $PY -u experiments/step4_gap_run.py "$SPEC" --workers 8 $([[ ${2:-} == quick ]] && echo --quick) ;;
  status) $PY experiments/step4_gap_readout.py "$OUT/*/*" ;;
  *) die "unknown command: $CMD" ;;
esac
