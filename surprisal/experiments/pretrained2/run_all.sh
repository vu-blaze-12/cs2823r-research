#!/bin/bash
# Pretrained reaction-world arm: fine-tune Qwen2.5-0.5B on the text world2b corpus (2 seeds), evaluate step 0
# (base model, few-shot, shared) and 6 checkpoints per seed, analyse.  Resumable: training resumes from
# ckpt/<run>_latest.pt, evaluation skips finished items and finished checkpoints.
#   bash experiments/pretrained2/run_all.sh
# Every GPU job goes through gpulock (MANDATORY).  WATERMARK 0.45 = hard MPS cap ~8.0 GB (raises instead of swapping).
# Disk: ~0.72 GB per checkpoint, 6 per seed (4.3 GB) + a transient 4.3 GB resume file while a seed trains.
set -e
# If training raises an MPS OOM at this cap, rerun with --micro 2 (same effective batch, slower).
cd "$(dirname "$0")"
PY=../../.venv/bin/python
export HF_HUB_OFFLINE=1
G="env PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.6 PYTORCH_MPS_LOW_WATERMARK_RATIO=0.5 $PY ../../gpulock.py -- $PY"
# Training needs more headroom than evaluation (OOM at the 0.45 cap with micro 2, 2026-11-26); 0.6 ~= 10.6 GB, used only while no other large GPU job runs.
GT="env PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.6 PYTORCH_MPS_LOW_WATERMARK_RATIO=0.5 $PY ../../gpulock.py -- $PY"
mkdir -p logs results ckpt
$PY textworld2.py > logs/textworld2_selftest.txt     # round-trip / tokenisation self-test (CPU); aborts on FAIL
[ -f results/QRW_s0_fs_items.csv ] || $G evaluate.py --name QRW --step 0 >> logs/eval_QRW_s0_fs.out 2>&1
for seed in 0 1; do
  run=QRW${seed}
  [ -f ckpt/${run}_s2000.pt ] || $GT train.py --name $run --seed $seed --steps 2000 --micro 2 \
      --save_at 50,100,200,500,1000,2000 >> logs/${run}_train.out 2>&1
  for s in 50 100 200 500 1000 2000; do
    [ -f results/${run}_s${s}_items.csv ] || $G evaluate.py --name $run --step $s >> logs/eval_${run}_s${s}.out 2>&1
  done
done
$PY analyze.py --runs QRW0 QRW1 | tee logs/analyze.out
