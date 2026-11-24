#!/bin/bash
# Forced-definition (exploitation) gate across XM3 training checkpoints, for the T-Q horizon test.
set -e
cd "$(dirname "$0")"
for s in 500 1000 2000 4000 8000; do
  ../../.venv/bin/python ../../gpulock.py -- ../../.venv/bin/python evaluate_macro.py --ckpt ckpt/XM3_s${s}.pt --N 512 --N_strat 64 --max_items 30
done
