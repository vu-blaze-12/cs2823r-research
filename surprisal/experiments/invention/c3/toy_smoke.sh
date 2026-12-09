#!/bin/bash
# Smoke test (spec step 3): A1 split 0 for 1k steps + one full evaluation; meanwhile three 300-step runs share
# the card to measure how many runs can share it.
source $ROOT/surprisal/experiments/invention/c3/env.sh
R=$ROOT/surprisal/experiments/invention/c3
bash $R/run_toy.sh A1 0 1000 500 &
sleep 20
for a in A0:1 A2:2 A1:3; do
  ( cd $ROOT/surprisal/experiments/synthetic2 && python train2.py --name probe_${a/:/_} --version v2debut --arm ${a%:*} \
      --split_seed ${a#*:} --steps 300 --save_at "" --eval_every 100000 --ckdir $OUT/probe_ck --logdir $OUT/logs \
      > $OUT/logs/probe_${a/:/_}.out 2>&1 ) &
done
wait
rm -rf $OUT/probe_ck
nvidia-smi >> $OUT/logs/host.txt 2>&1
echo SMOKE_DONE
