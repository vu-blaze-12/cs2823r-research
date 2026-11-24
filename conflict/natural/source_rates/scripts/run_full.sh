#!/bin/bash
# full (unsampled) count per source QID
cd "$(dirname "$0")/.."
for QID in "$@"; do
  sed "s/%QID%/$QID/" scripts/count_by_rank.rq.tmpl > raw/full_$QID.rq
  echo "### $QID $(date -u +%H:%M:%S)"
  python3 -u scripts/sparql.py raw/full_$QID.rq raw/full_$QID.json
  sleep 4
done
