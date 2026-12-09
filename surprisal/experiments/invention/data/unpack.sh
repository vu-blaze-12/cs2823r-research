#!/bin/sh
# Restore the raw per-checkpoint class CSVs and per-item CSVs (432 files, ~340 MB) to their original paths under
# results/ and c3runs/. Afterwards analyze.py and analyze_ladder.py run unchanged.
# invention_toy.tar.xz + invention_qwen.tar.xz hold one copy of each distinct file (PACKED_*.txt);
# COPIES.txt lists byte-identical duplicates ("source destination"), recreated by copying. MANIFEST.txt lists all 432.
set -e
cd "$(dirname "$0")/.."
tar -xJf data/invention_toy.tar.xz
tar -xJf data/invention_qwen.tar.xz
while read -r src dst; do mkdir -p "$(dirname "$dst")"; cp "$src" "$dst"; done < data/COPIES.txt
echo "restored $(wc -l < data/MANIFEST.txt | tr -d ' ') files"
