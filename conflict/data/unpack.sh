#!/bin/sh
# Restore every packed data file (model responses, prompts, gold, Wikidata pulls) to its original path.
# Run from anywhere; afterwards every pilot's collect/analyze script runs unchanged. See data/MANIFEST.txt.
cd "$(dirname "$0")/.." && tar -xJf data/conflict_data.tar.xz && echo "restored $(wc -l < data/MANIFEST.txt) files"
