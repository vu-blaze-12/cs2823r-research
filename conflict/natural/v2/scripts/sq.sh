#!/bin/bash
# usage: sq.sh queryfile outfile  -> writes JSON, prints http code and time
curl -s -G https://query.wikidata.org/sparql -H "Accept: application/sparql-results+json" \
  -A "cs2823r-research-bot/0.1 (academic project)" --max-time 60 \
  --data-urlencode "query@$1" -o "$2" -w "%{http_code} %{time_total}\n"
