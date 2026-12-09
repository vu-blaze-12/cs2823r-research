#!/bin/bash
# Toy grid job: runs the ARM:SPLIT list in $RUNS (set by the wrapper script) in parallel on one GPU.
source $ROOT/surprisal/experiments/invention/c3/env.sh
R=$ROOT/surprisal/experiments/invention/c3
for spec in $RUNS; do bash $R/run_toy.sh ${spec%:*} ${spec#*:} & sleep 5; done
wait
echo GRID_DONE
