#!/bin/bash
# Resume RW2c_wd0.1 (paused at ~31.5k on 2026-11-25 10:51 to give its GPU slot to the Qwen arm). train2.py resumes from ckpt/RW2c_wd0.1_latest.pt.
cd "$(dirname "$0")"
PY=../../.venv/bin/python
sleep 600   # let the Qwen job take the freed slot first
$PY ../../gpulock.py -- $PY train2.py --name RW2c_wd0.1 --version v2 --seed 0 --world_seed 0 --steps 48000 --schedule constant --wd 0.1 \
  --save_at 500,1000,2000,4000,8000,12000,16000,24000,32000,40000 >> logs/wd.out 2>&1
echo WD0.1 RESUME DONE $(date)
