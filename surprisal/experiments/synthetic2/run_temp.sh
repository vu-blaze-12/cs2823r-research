#!/bin/bash
# Temperature control: does sampling temperature undo the suppression?  Results: results/temp_<ckpt>.csv
cd "$(dirname "$0")"
PY=../../.venv/bin/python
for ck in RW2_s500 RW2_s1000 RW2_s2000 RW2_s4000 RW2_s8000 RW2 RW2r1_s1000 RW2r1 RW2s2_s1000 RW2s2; do
  [ -f results/temp_${ck}.csv ] || $PY ../../gpulock.py -- $PY temp_eval.py --ckpt ckpt/${ck}.pt --temps 1 1.25 1.5 2 2.5 3
done
echo TEMP DONE $(date)
