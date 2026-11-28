#!/bin/bash
# Prop 14(e)(iv) follow-up: wd 0 and wd 0.03 at constant LR, 24k steps (48k took ~10 h); each waits for a free gpulock slot.
cd "$(dirname "$0")"
PY=../../.venv/bin/python
G="$PY ../../gpulock.py -- $PY"
SAVE=500,1000,2000,4000,8000,12000,16000
for spec in "RW2c_wd0 0.0" "RW2c_wd0.03 0.03"; do
  set -- $spec
  [ -f ckpt/$1.pt ] || $G train2.py --name $1 --version v2 --seed 0 --world_seed 0 --steps 24000 --schedule constant --wd $2 --save_at $SAVE
done
echo WD2 DONE $(date)
