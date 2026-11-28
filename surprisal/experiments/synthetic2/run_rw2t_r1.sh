#!/bin/bash
# Second seed of the triad held-out class: RW2tr1 = world seed 1, model seed 1 (as RW2r1 for the pair class).
cd "$(dirname "$0")"
PY=../../.venv/bin/python
G="$PY ../../gpulock.py -- $PY"
export FORCED_ROWS=2048
[ -f ckpt/RW2tr1.pt ] || $G with2c.py --train_triad train2.py --name RW2tr1 --version v2 --seed 1 --world_seed 1
[ -f results/gate_RW2tr1_s1000.json ] || $G with2c.py gate2.py ckpt/RW2tr1_s1000.pt
for s in 500 1000 2000 4000 8000; do
  [ -f results/RW2tr1_s${s}_items.csv ] || $G with2c.py evaluate2.py --ckpt ckpt/RW2tr1_s${s}.pt --max_items 40
done
[ -f results/RW2tr1_items.csv ] || $G with2c.py evaluate2.py --ckpt ckpt/RW2tr1.pt --max_items 40 --matrix
echo RW2tr1 DONE $(date)
