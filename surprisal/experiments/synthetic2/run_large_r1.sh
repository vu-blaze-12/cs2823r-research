#!/bin/bash
# Second seed at 11.6M params: RW2Lr1 = d384, 6 layers, 8 heads, lr 6e-4 (RW2L recipe), world/model seed 1.
cd "$(dirname "$0")"
PY=../../.venv/bin/python
G="$PY ../../gpulock.py -- $PY"
export FORCED_ROWS=1024
[ -f ckpt/RW2Lr1.pt ] || $G train2.py --name RW2Lr1 --version v2 --seed 1 --world_seed 1 --d 384 --layers 6 --heads 8 --lr 6e-4
[ -f results/gate_RW2Lr1_s1000.json ] || $G gate2.py ckpt/RW2Lr1_s1000.pt
for s in 500 1000 2000 4000 8000; do
  [ -f results/RW2Lr1_s${s}_items.csv ] || $G evaluate2.py --ckpt ckpt/RW2Lr1_s${s}.pt --max_items 40
done
[ -f results/RW2Lr1_items.csv ] || $G evaluate2.py --ckpt ckpt/RW2Lr1.pt --max_items 40 --matrix
echo RW2Lr1 DONE $(date)
