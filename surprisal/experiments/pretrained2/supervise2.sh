#!/bin/bash
cd "$(dirname "$0")"
for i in 1 2 3 4 5 6 7 8; do
  ./run_seed2.sh >> logs/seed2.out 2>&1 && exit 0
  echo "relaunch $i $(date)" >> logs/seed2.out; sleep 30
done
