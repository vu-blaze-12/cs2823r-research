#!/bin/bash
# Extra seeds QRW${SEED} (NOT part of the pre-registered two-seed analysis; reported separately as a robustness addition).
# Same settings as run_all.sh (watermark 0.6, micro 2).
set -e
cd "$(dirname "$0")"
PY=../../.venv/bin/python
export HF_HUB_OFFLINE=1
G="env PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.6 PYTORCH_MPS_LOW_WATERMARK_RATIO=0.5 $PY ../../gpulock.py -- $PY"
run=QRW${SEED:-2}
[ -f ckpt/${run}_s2000.pt ] || $G train.py --name $run --seed ${SEED:-2} --steps 2000 --micro 2 --save_at 50,100,200,500,1000,2000 >> logs/${run}_train.out 2>&1
for s in 500 1000 2000 200 100 50; do
  [ -f results/${run}_s${s}_items.csv ] || $G evaluate.py --name $run --step $s >> logs/eval_${run}_s${s}.out 2>&1
done
echo SEED2 DONE $(date)
