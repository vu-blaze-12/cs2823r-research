#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p logs
python analyze.py --prefix Q3B --runs Q3B_0 Q3B_1 | tee logs/Q3B_primary_analysis.txt
python secondary.py --runs Q3B_0 Q3B_1 | tee logs/Q3B_secondary_analysis.txt
python write_results.py --prefix Q3B --model Qwen2.5-3B --output RESULTS_Q3B.md
