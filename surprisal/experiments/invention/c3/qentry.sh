#!/bin/bash
# Entry for H100 (JuiceFS) jobs: unpack the Qwen package, run the lanes named in lanes_$1.txt.
mkdir -p /home/job/code && tar --no-same-owner -xJf /workspace/qcode.tar.xz -C /home/job/code
export ROOT=/home/job/code
export QLANES="$(cat /workspace/lanes_$1.txt)"
exec bash $ROOT/surprisal/experiments/invention/c3/qwen_lanes.sh
