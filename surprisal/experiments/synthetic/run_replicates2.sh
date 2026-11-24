#!/bin/bash
# Round-2 review W2: seed replicates.
#   XM3nowdr1: wd 0, constant LR, world 1 / seed 1 (pairs with XM3r1, XM3lsr1)
#   XM3s2: original configuration, world 0, model seed 2 (a third XM3-type run)
set -e
cd "$(dirname "$0")"
G="../../.venv/bin/python ../../gpulock.py -- ../../.venv/bin/python"
run() {  # name, extra args
  $G train.py --world macro --full_explicit --n_known 18 --name $1 $2 --d 256 --layers 4 --heads 8 --steps 12000 --save_at 500,1000,2000,4000,8000 --eval_every 4000
  for s in 500 1000 2000 4000 8000; do $G evaluate_macro.py --ckpt ckpt/$1_s${s}.pt --N 512 --N_strat 64 --max_items 30; done
  $G evaluate_macro.py --ckpt ckpt/$1.pt --N 512 --N_strat 64 --max_items 30
}
run XM3nowdr1 "--wd 0 --schedule constant --seed 1 --world_seed 1"
run XM3s2 "--seed 2 --world_seed 0"
