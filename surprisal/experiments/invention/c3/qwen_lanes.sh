#!/bin/bash
# QLANES="lane;lane;..." where lane = "SIZE:ARM:SEED[:EVAL_STEP0],SIZE:ARM:SEED,...": lanes run concurrently,
# runs inside a lane run one after another (to bound GPU memory).
source $ROOT/surprisal/experiments/invention/c3/qwen_env.sh
IFS=';' read -ra LANES <<< "$QLANES"
for lane in "${LANES[@]}"; do
  (
    IFS=',' read -ra RUNS <<< "$lane"
    for spec in "${RUNS[@]}"; do
      IFS=: read SIZE ARM SEED E0 <<< "$spec"
      n=Q${SIZE}_${ARM}_seed${SEED}
      echo "[$(date -u +%T)] start $n" >> $OUT/logs/lanes.log
      EVAL_STEP0=${E0:-0} bash $Q/run_ladder.sh $SIZE $ARM $SEED $OUT/$n > $OUT/logs/$n.out 2>&1
      rc=$?   # captured before any command substitution (the date call below would reset $?)
      echo "[$(date -u +%T)] end $n exit $rc" >> $OUT/logs/lanes.log
      nvidia-smi --query-gpu=memory.used --format=csv >> $OUT/logs/lanes.log
    done
  ) &
  PIDS="${PIDS:-} $!"
  sleep 20
done
( while sleep 120; do echo "[$(date -u +%T)] $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader)" >> $OUT/logs/gpu.log; done ) &
MON=$!
wait $PIDS
kill $MON 2>/dev/null
echo QWEN_LANES_DONE
