#!/bin/bash
cd "$(dirname "$0")/.."
./scripts/run_sampled.sh Q21401824 1 2 3
./scripts/run_sampled.sh Q17299517 1 2 3
./scripts/run_sampled.sh Q19938912 1 2 3
./scripts/run_persons.sh Q36578 P227 03 14 25 48
./scripts/run_persons.sh Q13550863 P691 03 14 25 48 59 61 72 86 90
./scripts/run_persons.sh Q54919 P214 03 14 25 48 59 61 72 86 90
echo BATCH2_DONE
