#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p logs
for seed in 0 1; do
    name="Q15B_$seed"
    test -f "ckpt/${name}_s2000.pt"
    for step in 50 100 200 500 1000 2000; do
        python verify_evaluation.py --prefix Q15B --run "$name" --step "$step"
    done
done
for seed in 0 1; do
    name="Q15B_$seed"
    for step in 50 100 200 500 1000; do
        checkpoint="ckpt/${name}_s${step}.pt"
        if [ -f "$checkpoint" ]; then
            sha256sum "$checkpoint" | tee -a logs/pruned_checkpoints_sha256.txt
            rm -- "$checkpoint"
            printf 'Removed verified intermediate %s\n' "$checkpoint"
        fi
    done
done
