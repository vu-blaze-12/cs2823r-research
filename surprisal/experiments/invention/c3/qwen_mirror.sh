#!/bin/bash
# Run the ladder lanes in $QLANES (see qwen_lanes.sh) after downloading the models in $QSIZES one at a time;
# mirror progress to stdout every 5 minutes so the live job log shows it.
source $ROOT/surprisal/experiments/invention/c3/qwen_env.sh
python - >> $OUT/logs/pre.txt 2>&1 <<'PY'
import os
from huggingface_hub import snapshot_download
rev = {"3B": ("Qwen/Qwen2.5-3B", "3aab1f1954e9cc14eb9509a215f9e5ca08227a9b"),
       "1.5B": ("Qwen/Qwen2.5-1.5B", "8faed761d45a263340a0528343f099c05c9a4323"),
       "0.5B": ("Qwen/Qwen2.5-0.5B", "060db6499f32faf8b98477b0a26969ef7d8b9987")}
for s in os.environ["QSIZES"].split():
    print("downloaded", snapshot_download(rev[s][0], revision=rev[s][1]), flush=True)
PY
grep -v WARNING $OUT/logs/pre.txt | tail -5
bash $ROOT/surprisal/experiments/invention/c3/qwen_lanes.sh &
MAIN=$!
while kill -0 $MAIN 2>/dev/null; do
  sleep 300
  echo "=== $(date -u +%T) gpu $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader 2>/dev/null) ram $(free -g | awk '/Mem/{print $3"G used"}')"
  grep -E "start|end" $OUT/logs/lanes.log 2>/dev/null | tail -6
  for f in $OUT/logs/Q*.out; do [ -f "$f" ] && echo "$(basename $f): $(tail -c 400 $f | tr '\r' '\n' | grep -v '^$' | tail -1)"; done
done
wait $MAIN
echo QWEN_MIRROR_DONE
