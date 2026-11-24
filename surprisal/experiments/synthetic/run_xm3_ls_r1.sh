#!/bin/bash
# Replicate of the label-smoothing control on world 1 / seed 1 (pairs with XM3r1).
# Thm 8 predicts the invention-bit rise should plateau; a count/Bayesian "evidence of absence" account predicts continued log growth.
set -e
cd "$(dirname "$0")"
G="../../.venv/bin/python ../../gpulock.py -- ../../.venv/bin/python"
$G train.py --world macro --full_explicit --n_known 18 --name XM3lsr1 --label_smoothing 0.05 --seed 1 --world_seed 1 --d 256 --layers 4 --heads 8 --steps 12000 --save_at 500,1000,2000,4000,8000 --eval_every 4000
for s in 500 1000 2000 4000 8000; do $G evaluate_macro.py --ckpt ckpt/XM3lsr1_s${s}.pt --N 512 --N_strat 64 --max_items 30; done
$G evaluate_macro.py --ckpt ckpt/XM3lsr1.pt --N 512 --N_strat 64 --max_items 30
