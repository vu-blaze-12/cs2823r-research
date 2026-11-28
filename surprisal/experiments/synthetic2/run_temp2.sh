#!/bin/bash
# Reduced temperature sweep (replaces run_temp.sh after RW2_s500): early vs final for 4 seeds + RW2 4k.
cd "$(dirname "$0")"
PY=../../.venv/bin/python
while pgrep -f "temp_eval.py --ckpt ckpt/RW2_s500.pt" > /dev/null; do sleep 30; done
for ck in RW2 RW2_s1000 RW2r1 RW2r1_s1000 RW2s2 RW2s2_s1000 RW2r2 RW2r2_s1000 RW2_s4000; do
  [ -f results/temp_${ck}.csv ] || $PY ../../gpulock.py -- $PY temp_eval.py --ckpt ckpt/${ck}.pt --temps 1 1.5 2 3
done
echo TEMP2 DONE $(date)
