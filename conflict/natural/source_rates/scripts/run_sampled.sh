#!/bin/bash
# sampled count: statements whose IRI (lower-cased) ends with suffix SUF (1/16^len(SUF) of statements)
cd "$(dirname "$0")/.."
QID=$1; shift
for SUF in "$@"; do
  sed -e "s/%QID%/$QID/" -e "s/%SUF%/$SUF/" scripts/count_by_rank_sampled.rq.tmpl > raw/samp_${QID}_$SUF.rq
  echo "### $QID suffix=$SUF $(date -u +%H:%M:%S)"
  python3 -u scripts/sparql.py raw/samp_${QID}_$SUF.rq raw/samp_${QID}_$SUF.json
  sleep 4
done
