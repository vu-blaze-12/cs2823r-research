#!/bin/bash
# World-2 v2 full protocol: evaluate RW2 checkpoints, then label-smoothing control RW2ls, then replicate RW2r1.
# One GPU job at a time via gpulock. Run from this directory.
set -e
cd "$(dirname "$0")"
G="../../.venv/bin/python ../../gpulock.py -- ../../.venv/bin/python"
ev() {  # $1 = run tag
  for s in 500 1000 2000 4000 8000; do
    [ -f results/$1_s${s}_items.csv ] || $G evaluate2.py --ckpt ckpt/$1_s${s}.pt --max_items 40
  done
  [ -f results/$1_items.csv ] || $G evaluate2.py --ckpt ckpt/$1.pt --max_items 40 $2
}
while [ ! -f ckpt/RW2.pt ]; do sleep 30; done
ev RW2 --matrix
$G train2.py --name RW2ls --version v2 --label_smoothing 0.05
ev RW2ls
$G train2.py --name RW2r1 --version v2 --world_seed 1 --seed 1
ev RW2r1
echo CHAIN DONE
