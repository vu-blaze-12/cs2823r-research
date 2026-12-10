#!/bin/bash
# Resume of run_v3.sh after the RW2t eval OOM (forced() is now chunked, see common2.FORCED_ROWS).
set -e
cd "$(dirname "$0")"
PY=../../.venv/bin/python
G="$PY ../../gpulock.py -- $PY"
ev() {
  for s in 500 1000 2000 4000 8000; do
    [ -f results/$1_s${s}_items.csv ] || $G $2 evaluate2.py --ckpt ckpt/$1_s${s}.pt --max_items 40
  done
  [ -f results/$1_items.csv ] || $G $2 evaluate2.py --ckpt ckpt/$1.pt --max_items 40 --matrix
}
ev RW2t with2c.py
[ -f ckpt/RW2L.pt ] || $G train2.py --name RW2L --version v2 --seed 0 --world_seed 0 --d 384 --layers 6 --heads 8 --lr 6e-4
[ -f results/gate_RW2L_s1000.json ] || $G gate2.py ckpt/RW2L_s1000.pt
ev RW2L ""
echo V3B DONE $(date)
