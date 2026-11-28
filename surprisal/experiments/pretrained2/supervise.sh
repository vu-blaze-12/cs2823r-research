#!/bin/bash
# Relaunch run_all.sh (resumable) if it exits before the analysis is written; at most 8 relaunches.
cd "$(dirname "$0")"
for i in 1 2 3 4 5 6 7 8; do
  while pgrep -f "bash run_all.sh" > /dev/null; do sleep 60; done
  [ -s logs/analyze.out ] && { echo "analysis present; done $(date)"; exit 0; }
  echo "relaunch $i at $(date)"; sleep 30
  nohup bash run_all.sh > logs/run_all.out 2>&1 &
  sleep 30
done
