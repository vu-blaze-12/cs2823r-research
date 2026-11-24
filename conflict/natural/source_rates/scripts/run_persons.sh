#!/bin/bash
# person-driven sample: items carrying identifier property IDPROP (any rank) whose QID ends in decimal suffix SUF
cd "$(dirname "$0")/.."
QID=$1; IDPROP=$2; shift 2
for SUF in "$@"; do
  sed -e "s/%QID%/$QID/" -e "s/%SUF%/$SUF/" -e "s/%IDPROP%/$IDPROP/" scripts/count_by_rank_persons.rq.tmpl > raw/pers_${QID}_${IDPROP}_$SUF.rq
  echo "### $QID via $IDPROP suffix=$SUF $(date -u +%H:%M:%S)"
  python3 -u scripts/sparql.py raw/pers_${QID}_${IDPROP}_$SUF.rq raw/pers_${QID}_${IDPROP}_$SUF.json
  sleep 4
done
