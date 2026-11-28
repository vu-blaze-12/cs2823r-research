#!/bin/bash
# Prop 14(e)(iv): does the proposal horizon saturate under AdamW, at a level ~ 1/lambda?  Constant LR (after 500-step
# warmup), 48k steps, weight decay 0.1 / 0.03 / 0.  Same world and model seed as RW2.  Queued behind the v3b/small jobs.
cd "$(dirname "$0")"
PY=../../.venv/bin/python
G="$PY ../../gpulock.py -- $PY"
SAVE=500,1000,2000,4000,8000,12000,16000,24000,32000,40000
for spec in "RW2c_wd0.1 0.1" "RW2c_wd0 0.0" "RW2c_wd0.03 0.03"; do
  set -- $spec
  [ -f ckpt/$1.pt ] || $G train2.py --name $1 --version v2 --seed 0 --world_seed 0 --steps 48000 --schedule constant --wd $2 --save_at $SAVE
done
echo WD DONE $(date)
