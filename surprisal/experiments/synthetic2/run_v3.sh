#!/bin/bash
# RESULTS_v3 GPU runs, queued after run_seeds2.sh: (3) RW2t = triad held-out class, (4) RW2L = ~11M params.
# One GPU job at a time, each through gpulock.
set -e
cd "$(dirname "$0")"
PY=../../.venv/bin/python
G="$PY ../../gpulock.py -- $PY"
while pgrep -f run_seeds2.sh > /dev/null; do sleep 60; done
echo "seeds2 finished $(date)"
ev() {  # $1 = run tag, $2 = wrapper prefix
  for s in 500 1000 2000 4000 8000; do
    [ -f results/$1_s${s}_items.csv ] || $G $2 evaluate2.py --ckpt ckpt/$1_s${s}.pt --max_items 40
  done
  [ -f results/$1_items.csv ] || $G $2 evaluate2.py --ckpt ckpt/$1.pt --max_items 40 --matrix
}
# (3) second held-out class
$G with2c.py --train_triad train2.py --name RW2t --version v2 --seed 0 --world_seed 0
[ -f results/gate_RW2t_s1000.json ] || $G with2c.py gate2.py ckpt/RW2t_s1000.pt
ev RW2t with2c.py
# (4) larger model (world-1 XM3L recipe: d 384, 6 layers, 8 heads, lr 6e-4)
$G train2.py --name RW2L --version v2 --seed 0 --world_seed 0 --d 384 --layers 6 --heads 8 --lr 6e-4
[ -f results/gate_RW2L_s1000.json ] || $G gate2.py ckpt/RW2L_s1000.pt
ev RW2L ""
echo V3 DONE $(date)
