#!/bin/bash
# Scale arm of the E2 horizon: larger model (d=384, 6 layers, ~10.7M) on the seed-0 world, same protocol as XM3.
set -e
cd "$(dirname "$0")"
G="../../.venv/bin/python ../../gpulock.py -- ../../.venv/bin/python"
$G train.py --world macro --full_explicit --n_known 18 --name XM3L --d 384 --layers 6 --heads 8 --lr 6e-4 --steps 12000 --save_at 500,1000,2000,4000,8000 --eval_every 4000
for s in 500 1000 2000 4000 8000; do $G evaluate_macro.py --ckpt ckpt/XM3L_s${s}.pt --N 512 --N_strat 64 --max_items 30; done
$G evaluate_macro.py --ckpt ckpt/XM3L.pt --N 512 --N_strat 64 --max_items 30
