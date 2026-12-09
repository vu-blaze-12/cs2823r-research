#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${HF_HUB_CACHE:?Set HF_HUB_CACHE to the pinned workspace cache}"
export HF_HUB_OFFLINE=1 PT_DEVICE=cuda PYTHONUNBUFFERED=1
export RW_MODEL=Qwen/Qwen2.5-3B RW_REVISION=3aab1f1954e9cc14eb9509a215f9e5ca08227a9b
if [ ! -f results/Q3B_pilot_choice.txt ]; then
    printf '%s\n' 'Running the 3B high-rate 200-step pilot'
    if python train.py --name Q3B_PILOT_high --seed 0 --lr 0.0001 --steps 2000 --stop_after 200 --save_at '' --eval_every 100 --resume_every 0; then
        :
    elif grep -q '"event": "nonfinite"' logs/Q3B_PILOT_high_train.jsonl; then
        printf '%s\n' 'High-rate pilot became non-finite; running the lower-rate pilot'
    else
        exit 1
    fi
    printf '%s\n' 'Running the 3B low-rate 200-step pilot'
    python train.py --name Q3B_PILOT_low --seed 0 --lr 0.00003 --steps 2000 --stop_after 200 --save_at '' --eval_every 100 --resume_every 0
    python select_pilot.py --prefix Q3B
fi
lr=$(cat results/Q3B_pilot_choice.txt)
printf 'Using pilot-selected learning rate %s\n' "$lr"
python evaluate.py --name Q3B --step 0
for seed in 0 1; do
    name="Q3B_$seed"
    if [ ! -f "ckpt/${name}_s2000.pt" ]; then
        printf 'Training %s\n' "$name"
        python train.py --name "$name" --seed "$seed" --lr "$lr" --steps 2000
    fi
    for step in 50 100 200 500 1000 2000; do
        checkpoint="ckpt/${name}_s${step}.pt"
        if [ -f "$checkpoint" ]; then
            printf 'Evaluating %s step %s\n' "$name" "$step"
            python evaluate.py --name "$name" --step "$step"
            python verify_evaluation.py --prefix Q3B --run "$name" --step "$step"
            if [ "$step" -ne 2000 ]; then
                sha256sum "$checkpoint" | tee -a logs/pruned_checkpoints_sha256.txt
                rm -- "$checkpoint"
                printf 'Removed verified intermediate %s\n' "$checkpoint"
            fi
        else
            python verify_evaluation.py --prefix Q3B --run "$name" --step "$step"
        fi
    done
done
