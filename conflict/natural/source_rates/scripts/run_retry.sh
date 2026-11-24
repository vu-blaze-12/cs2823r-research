#!/bin/bash
# retry each timed-out shard once
cd "$(dirname "$0")/.."
./scripts/run_sampled.sh Q21401824 1 3
./scripts/run_sampled.sh Q17299517 1
./scripts/run_sampled.sh Q19938912 1 2
./scripts/run_persons.sh Q36578 P227 03 14 48
./scripts/run_persons.sh Q54919 P214 03 14 25 59 61 72 86 90
echo RETRY_DONE
