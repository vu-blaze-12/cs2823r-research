#!/bin/bash
# Extra world-2 seeds (anticipating a reviewer request): RW2s2 (world 0, model seed 2) and RW2r2 (world 2, seed 2).
set -e
cd "$(dirname "$0")"
G="../../.venv/bin/python ../../gpulock.py -- ../../.venv/bin/python"
ev() { for s in 500 1000 2000 4000 8000; do [ -f results/$1_s${s}_items.csv ] || $G evaluate2.py --ckpt ckpt/$1_s${s}.pt --max_items 40; done
       [ -f results/$1_items.csv ] || $G evaluate2.py --ckpt ckpt/$1.pt --max_items 40; }
$G train2.py --name RW2s2 --version v2 --seed 2 --world_seed 0; ev RW2s2
$G train2.py --name RW2r2 --version v2 --seed 2 --world_seed 2; ev RW2r2
echo SEEDS DONE
