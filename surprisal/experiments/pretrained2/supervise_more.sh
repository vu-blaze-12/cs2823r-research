#!/bin/bash
# Extension seeds QRW3, QRW4 (not pre-registered), sequential, each with up to 6 relaunches.
cd "$(dirname "$0")"
for seed in 3 4; do
  for i in 1 2 3 4 5 6; do
    SEED=$seed ./run_seedN.sh >> logs/seed${seed}.out 2>&1 && break
    echo "relaunch $i $(date)" >> logs/seed${seed}.out; sleep 30
  done
done
echo ALL EXT DONE $(date) >> logs/seed4.out
