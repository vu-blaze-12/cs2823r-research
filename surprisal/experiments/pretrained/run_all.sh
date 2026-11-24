#!/bin/bash
# Full pretrained E2 run: fine-tune Qwen2.5-0.5B on the text XM3 corpus, evaluate 6 checkpoints (0 few-shot, 50..1000), analyse.
# Rerun:  bash experiments/pretrained/run_all.sh     (resumable: training and each evaluation skip finished work)
set -e
cd "$(dirname "$0")"
PY=../../.venv/bin/python
G="env PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.72 $PY ../../gpulock.py -- $PY"
$PY textworld.py                                     # tokenisation / round-trip self-test
[ -f ckpt/Q05_s1000.pt ] || $G train.py --name Q05 --steps 1000 --save_at 50,100,200,500,1000
for s in 0 50 100 200 500 1000; do
  tag=Q05_s${s}; [ $s = 0 ] && tag=Q05_s0_fs
  [ -f results/${tag}_items.csv ] || $G evaluate.py --name Q05 --step $s
done
$PY analyze.py Q05
