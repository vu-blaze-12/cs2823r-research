#!/bin/bash
# usage: fetch.sh YEAR [model-prefix]  -> weights/<prefix>-YEAR.bin (atomic rename when complete)
Y=$1; PFX=${2:-chrono-gpt-v1}
D="$(dirname "$0")/weights"; mkdir -p "$D"
OUT="$D/$PFX-$Y.bin"
[ -f "$OUT" ] && exit 0
curl -sL --retry 5 -C - -o "$OUT.part" "https://huggingface.co/manelalab/$PFX-${Y}1231/resolve/main/pytorch_model.bin" && mv "$OUT.part" "$OUT"
