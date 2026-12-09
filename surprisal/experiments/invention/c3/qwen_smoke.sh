#!/bin/bash
# Qwen smoke (spec step 5): 0.5B, A1, 60 steps (ckpt 50), 3 items per type + step 0; times training and eval.
source $ROOT/surprisal/experiments/invention/c3/qwen_env.sh
t0=$(date +%s)
STEPS=60 SAVE_AT=50 N_ITEMS=3 bash $Q/run_ladder.sh 0.5B A1 0 $OUT/Q0.5B_smoke > $OUT/logs/smoke_driver.out 2>&1; echo "exit $?" >> $OUT/logs/smoke_driver.out
echo "{\"wall_s\": $(( $(date +%s) - t0 ))}" > $OUT/logs/smoke_time.json
df -h $HOME $OUT >> $OUT/logs/host.txt 2>&1; nvidia-smi >> $OUT/logs/host.txt 2>&1
echo QWEN_SMOKE_DONE
