#!/bin/zsh
# Scale comparison on the first 10 instances of the 1.5B selection (same items for every model).
# Waits for the 1.5B main run to finish, then runs one GPU job at a time through the lock.
cd "/Users/aaron/Desktop/CS 2823r/surprisal"
while pgrep -f "run_main.py --model 1.5b" > /dev/null; do sleep 30; done
for m in 0.5b 3b; do
  .venv/bin/python gpulock.py -- .venv/bin/python -u experiments/countdown/run_main.py --model $m \
    --sel selected_1.5b.json --limit 10 --conds U,h1,h1_pr,h2 > experiments/countdown/logs/main_$m.log 2>&1
done
