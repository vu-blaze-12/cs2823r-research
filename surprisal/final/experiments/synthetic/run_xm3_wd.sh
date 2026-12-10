#!/bin/bash
# Saturation test (theorems.md conjecture): with stronger weight decay, invention bits on gap items should plateau.
set -e
cd "$(dirname "$0")"
G="../../.venv/bin/python ../../gpulock.py -- ../../.venv/bin/python"
$G train.py --world macro --full_explicit --n_known 18 --name XM3wd5 --wd 0.5 --d 256 --layers 4 --heads 8 --steps 12000 --save_at 500,1000,2000,4000,8000 --eval_every 4000
for s in 500 1000 2000 4000 8000; do $G evaluate_macro.py --ckpt ckpt/XM3wd5_s${s}.pt --N 512 --N_strat 64 --max_items 30; done
$G evaluate_macro.py --ckpt ckpt/XM3wd5.pt --N 512 --N_strat 64 --max_items 30
