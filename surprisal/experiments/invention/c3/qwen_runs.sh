#!/bin/bash
# Run the ladder specs in $QRUNS ("SIZE:ARM:SEED[:EVAL_STEP0]" ...) in parallel on one GPU.
source $ROOT/surprisal/experiments/invention/c3/qwen_env.sh
for spec in $QRUNS; do
  IFS=: read SIZE ARM SEED E0 <<< "$spec"
  ( EVAL_STEP0=${E0:-0} bash $Q/run_ladder.sh $SIZE $ARM $SEED $OUT/Q${SIZE}_${ARM}_seed${SEED} \
      > $OUT/logs/Q${SIZE}_${ARM}_seed${SEED}.out 2>&1; echo "exit $?" >> $OUT/logs/Q${SIZE}_${ARM}_seed${SEED}.out ) &
  sleep 30
done
wait
echo QWEN_RUNS_DONE
