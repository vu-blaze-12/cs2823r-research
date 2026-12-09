#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${HF_HUB_CACHE:?Set HF_HUB_CACHE to the pinned workspace cache}"
export HF_HUB_OFFLINE=1 PT_DEVICE=cuda PYTHONUNBUFFERED=1
export RW_MODEL=Qwen/Qwen2.5-1.5B RW_REVISION=8faed761d45a263340a0528343f099c05c9a4323
printf '%s\n' 'Running 20-step 1.5B training smoke test'
python train.py --name Q15B_SMOKE --seed 0 --steps 2000 --stop_after 20 --save_at 20 --eval_every 20 --resume_every 0
printf '%s\n' 'Evaluating one gap, comb, and base item at the smoke checkpoint'
python evaluate.py --name Q15B_SMOKE --step 20 --n_items 1
python check_smoke.py
