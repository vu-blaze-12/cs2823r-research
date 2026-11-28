#!/bin/bash
# Model-size axis: RW2S = d128, 4 layers, 4 heads (~0.9M params), world/model seed 0 (same as RW2).
cd "$(dirname "$0")"
PY=../../.venv/bin/python
G="$PY ../../gpulock.py -- $PY"
[ -f ckpt/RW2S.pt ] || $G train2.py --name RW2S --version v2 --seed 0 --world_seed 0 --d 128 --layers 4 --heads 4
[ -f results/gate_RW2S_s1000.json ] || $G gate2.py ckpt/RW2S_s1000.pt
for s in 500 1000 2000 4000 8000; do
  [ -f results/RW2S_s${s}_items.csv ] || $G evaluate2.py --ckpt ckpt/RW2S_s${s}.pt --max_items 40
done
[ -f results/RW2S_items.csv ] || $G evaluate2.py --ckpt ckpt/RW2S.pt --max_items 40 --matrix
echo SMALL DONE $(date)
