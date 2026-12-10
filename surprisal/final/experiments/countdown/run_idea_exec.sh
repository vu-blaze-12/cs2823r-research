#!/bin/zsh
# Idea-vs-execution scale test (pre-registered in RESULTS.md): same 24 instances as the 1.5B pilot.
# 1) 3B bf16: U, own h1, own h2, and the 1.5B's h1 forced (hx).  2) 1.5B: the 3B's h1 forced (hx).
# Resume-safe: run_main.py skips (instance, arm) records already in data/main_<model>.jsonl.
cd "/Users/aaron/Desktop/CS 2823r/surprisal"
export COUNTDOWN_MEM_GB=10
PY=.venv/bin/python
$PY gpulock.py -- $PY -u experiments/countdown/run_main.py --model 3b16 --sel selected_1.5b.json \
  --limit 24 --conds U,h1,h2,hx --cross_from 1.5b >> experiments/countdown/logs/main_3b16.log 2>&1
$PY gpulock.py -- $PY -u experiments/countdown/run_main.py --model 1.5b --sel selected_1.5b.json \
  --limit 24 --conds hx --cross_from 3b16 >> experiments/countdown/logs/main_1.5b_hx.log 2>&1
