#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${HF_HUB_CACHE:?Set HF_HUB_CACHE to the pinned workspace cache}"
export HF_HUB_OFFLINE=1 PT_DEVICE=cuda PYTHONUNBUFFERED=1
export RW_MODEL=Qwen/Qwen2.5-3B RW_REVISION=3aab1f1954e9cc14eb9509a215f9e5ca08227a9b
if [ -f results/Q3B_pilot_choice.txt ]; then
    printf '%s\n' 'A 3B pilot selection already exists; preserving it.'
    exit 0
fi
printf '%s\n' 'Running the 3B high-rate 200-step pilot'
if python train.py --name Q3B_PILOT_high --seed 0 --lr 0.0001 --steps 2000 --stop_after 200 --save_at '' --eval_every 100 --resume_every 0; then
    :
elif grep -q '"event": "nonfinite"' logs/Q3B_PILOT_high_train.jsonl; then
    printf '%s\n' 'High-rate pilot became non-finite; testing the lower rate'
else
    exit 1
fi
printf '%s\n' 'Running the 3B low-rate 200-step pilot'
python train.py --name Q3B_PILOT_low --seed 0 --lr 0.00003 --steps 2000 --stop_after 200 --save_at '' --eval_every 100 --resume_every 0
python select_pilot.py --prefix Q3B
printf '%s\n' 'Timing one preregistered step-0 item of each type'
python evaluate.py --name Q3B --step 0 --n_items 1
