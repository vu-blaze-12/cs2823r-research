#!/usr/bin/env bash
# Recompute the paper's numbers and redraw its figures from measurements/. No GPU and no training.
# Figures go to measurements/figures/ (Figure C.1: measurements/graph/results/fig_graph.pdf).
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-python}
export DD_RUNS=measurements
$PY -m discovery_distance.reaction.analyze                # Section 4, Table B.1
$PY -m discovery_distance.reaction.weight_decay analyze   # App. B, weight decay
$PY -m discovery_distance.qwen.analyze --prefix Q0.5B --runs Q0.5B_seed0 Q0.5B_seed1   # Table 1, 0.5B column
$PY -m discovery_distance.invention.analyze               # Section 5, toy models
$PY -m discovery_distance.qwen.analyze_invention          # Section 5, Qwen2.5; Table D.1
$PY -m discovery_distance.graph.analyze                   # App. C
$PY -m discovery_distance.graph.gate
$PY -m discovery_distance.paper_figures
