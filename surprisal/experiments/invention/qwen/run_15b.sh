#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${HF_HUB_CACHE:?Set HF_HUB_CACHE to the pinned workspace cache}"
export HF_HUB_OFFLINE=1 PT_DEVICE=cuda PYTHONUNBUFFERED=1
export RW_MODEL=Qwen/Qwen2.5-1.5B RW_REVISION=8faed761d45a263340a0528343f099c05c9a4323
printf '%s\n' 'Evaluating the base model with the preregistered few-shot prompt'
python evaluate.py --name Q15B --step 0
for seed in 0 1; do
    name="Q15B_$seed"
    if [ ! -f "ckpt/${name}_s2000.pt" ]; then
        printf 'Training %s\n' "$name"
        python train.py --name "$name" --seed "$seed" --steps 2000
    fi
    for step in 50 100 200 500 1000 2000; do
        test -f "ckpt/${name}_s${step}.pt"
        printf 'Evaluating %s step %s\n' "$name" "$step"
        python evaluate.py --name "$name" --step "$step"
    done
done
