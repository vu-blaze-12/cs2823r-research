#!/bin/bash
# Closer to the theorem's assumptions (review W2): no weight decay and a constant LR, so the parameter norm is
# free to grow. Thm 8 predicts norm and logit-gap growth with continued invention-bit growth.
set -e
cd "$(dirname "$0")"
G="../../.venv/bin/python ../../gpulock.py -- ../../.venv/bin/python"
$G train.py --world macro --full_explicit --n_known 18 --name XM3nowd --wd 0 --schedule constant --d 256 --layers 4 --heads 8 --steps 12000 --save_at 500,1000,2000,4000,8000 --eval_every 4000
for s in 500 1000 2000 4000 8000; do $G evaluate_macro.py --ckpt ckpt/XM3nowd_s${s}.pt --N 512 --N_strat 64 --max_items 30; done
$G evaluate_macro.py --ckpt ckpt/XM3nowd.pt --N 512 --N_strat 64 --max_items 30
