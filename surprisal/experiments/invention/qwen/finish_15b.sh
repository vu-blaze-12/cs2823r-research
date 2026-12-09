#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p logs
python analyze.py --prefix Q15B --runs Q15B_0 Q15B_1 | tee logs/Q15B_primary_analysis.txt
python secondary.py --runs Q15B_0 Q15B_1 | tee logs/Q15B_secondary_analysis.txt
python write_results.py --prefix Q15B --model Qwen2.5-1.5B
