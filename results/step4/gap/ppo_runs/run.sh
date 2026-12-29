#!/bin/bash
# run.sh <results dir> <env> <run id> <method> <episodes> <seeds, quoted> [extra --set items...]
set -u
D=$1 ENV=$2 ID=$3 M=$4 EP=$5 SEEDS=$6; shift 6
case $M in noreg) G="g.use_regularization=False g.stack=True" ;; swap) G="g.l_minus_on=dispreferred g.stack=True g.stack_up=True" ;; *) exit 1 ;; esac
export NPROC=1
cd /Users/codyqiu/reward-hacking-with-observer
exec nice -n 5 .venv/bin/python experiments/step3_ppo.py --env "$ENV" --run-id "$ID" --seeds $SEEDS --results-dir "$D" --set $G pbrr.kind=rule pbrr.noise=0.0 task.hidden=True anneal.last=0.25 anneal.floor=0.1 n_envs=64 ppo.batch_size=1600 episodes=$EP "$@" --hypothesis "local check"
