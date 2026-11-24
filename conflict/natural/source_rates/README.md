# Empirical reliability proxy for reference sources (Wikidata deprecation rates)

For each source S, we count **date-of-birth (P569) statements on humans** (`wdt:P31 wd:Q5`) that carry at least one reference with **stated in (pr:P248) = S**, split by statement rank, and report the **deprecation rate** = deprecated / (deprecated + normal + preferred), plus the stricter variant counting only deprecated statements that carry a **reason for deprecated rank (pq:P2241)** qualifier. 95% intervals are Wilson score intervals on the (sample) counts.

Files: `rates.json` (all numbers, per-source mode, shards, query timestamps; alternate QIDs nested under each source), `raw/*.rq` + `raw/*.json` (every query sent and its raw WDQS response, including failed/timeout attempts), `scripts/` (`sparql.py` curl driver, `run_full.sh`, `run_sampled.sh`, `run_persons.sh`, `run_batch2.sh`, `run_retry.sh`, `aggregate.py`, `make_readme.py`).

## Provenance

- Endpoint `https://query.wikidata.org/sparql` (WDQS, main graph), HTTP GET via `curl`, User-Agent `cs2823r-research-bot/0.1 (academic project)`, 70 s client timeout (server limit 60 s), ≥4 s pause between queries, exponential back-off on HTTP 429. (POST requests were rate-limited with `retry-after: 1000`, so all counted queries used GET.)
- Successful queries ran between **2026-11-23T03:46:50Z** and **2026-11-23T05:19:55Z** (UTC); each query's own timestamp is in `rates.json` (`queries_utc`) and `raw/*.json`. Wikidata is live data; re-running will give slightly different numbers.
- QIDs were found with `wbsearchentities` (English label search) on 2026-11-23. Where label search returned several plausible items, the item matching the named work was used as primary and the others were also counted and reported as alternates (they are *not* pooled).

## Results

| source | QID | counting | statements counted | deprecated | dep. w/ P2241 | normal / preferred | dep. rate [Wilson 95%] | dep.-with-reason rate [95%] |
|---|---|---|---|---|---|---|---|---|
| The Peerage | Q21401824 | stmt-sample 0.125 | 37,585 (≈300,680 est.) | 34 | 22 | 37,193 / 358 | 0.09% [0.06, 0.13] | 0.06% [0.04, 0.09] |
| CERL Thesaurus | Q60909659 | full | 49,504 | 160 | 65 | 48,060 / 1,284 | 0.32% [0.28, 0.38] | 0.13% [0.10, 0.17] |
| Integrated Authority File (GND) | Q36578 | person-sample 0.04 via P227 | 46,075 (≈1,151,875 est.) | 50 | 14 | 44,630 / 1,395 | 0.11% [0.08, 0.14] | 0.03% [0.02, 0.05] |
| Bibliothèque nationale de France (BnF authorities) | Q19938912 | stmt-sample 0.125 | 23,101 (≈184,808 est.) | 110 | 30 | 20,812 / 2,179 | 0.48% [0.40, 0.57] | 0.13% [0.09, 0.19] |
| Virtual International Authority File (VIAF) | Q54919 | person-sample 0.03 via P214 | 1,689 (≈56,300 est.) | 6 | 3 | 1,562 / 121 | 0.36% [0.16, 0.77] | 0.18% [0.06, 0.52] |
| Social Networks and Archival Context (SNAC) | Q29861311 | full | 101,928 | 273 | 115 | 95,132 / 6,523 | 0.27% [0.24, 0.30] | 0.11% [0.09, 0.14] |
| Dizionario Biografico degli Italiani | Q1128537 | full | 9,758 | 21 | 11 | 8,230 / 1,507 | 0.22% [0.14, 0.33] | 0.11% [0.06, 0.20] |
| Find a Grave | Q63056 | full | 65,498 | 160 | 66 | 60,397 / 4,941 | 0.24% [0.21, 0.29] | 0.10% [0.08, 0.13] |
| Library of Congress Authorities | Q13219454 | full | 46,979 | 264 | 106 | 40,462 / 6,253 | 0.56% [0.50, 0.63] | 0.23% [0.19, 0.27] |
| RKDartists | Q17299517 | stmt-sample 0.1875 | 14,099 (≈75,195 est.) | 63 | 25 | 12,770 / 1,266 | 0.45% [0.35, 0.57] | 0.18% [0.12, 0.26] |
| Union List of Artist Names (ULAN) | Q2494649 | full | 20,151 | 120 | 30 | 19,882 / 149 | 0.60% [0.50, 0.71] | 0.15% [0.10, 0.21] |
| Benezit Dictionary of Artists | Q24255573 | full | 30,563 | 147 | 56 | 26,226 / 4,190 | 0.48% [0.41, 0.56] | 0.18% [0.14, 0.24] |
| Oxford Dictionary of National Biography | Q17565097 | full | 16,948 | 43 | 11 | 16,462 / 443 | 0.25% [0.19, 0.34] | 0.06% [0.04, 0.12] |
| The History of Parliament | Q7739799 | full | 1,347 | 4 | 2 | 1,267 / 76 | 0.30% [0.12, 0.76] | 0.15% [0.04, 0.54] |
| Biographical Dictionary of the Czech Lands | Q29538944 | full | 81 | 1 | 1 | 67 / 13 | 1.23% [0.22, 6.67] | 1.23% [0.22, 6.67] |
| Czech National Authority Database (NKC) | Q13550863 | person-sample 0.1 via P691 | 36,923 (≈369,230 est.) | 77 | 24 | 36,310 / 536 | 0.21% [0.17, 0.26] | 0.07% [0.04, 0.10] |
| Geni.com | Q2621214 | full | 5,223 | 30 | 24 | 4,775 / 418 | 0.57% [0.40, 0.82] | 0.46% [0.31, 0.68] |
| WikiTree | Q1074931 | full | 74,653 | 44 | 23 | 73,992 / 617 | 0.06% [0.04, 0.08] | 0.03% [0.02, 0.05] |
| FamilySearch | Q3066228 | full | 1,003 | 2 | 0 | 771 / 230 | 0.20% [0.05, 0.72] | 0.00% [0.00, 0.38] |
| Prabook | Q25328680 | full | 7,298 | 53 | 25 | 4,200 / 3,045 | 0.73% [0.56, 0.95] | 0.34% [0.23, 0.51] |

Alternate / related QIDs (counted with the same method, not merged into the rows above):

| source | QID | counting | statements counted | deprecated | dep. w/ P2241 | normal / preferred | dep. rate [Wilson 95%] | dep.-with-reason rate [95%] |
|---|---|---|---|---|---|---|---|---|
| general catalog of BnF (alt. for Bibliothèque nationale de France (BnF authorities)) | Q15222191 | full | 3,903 | 36 | 12 | 3,512 / 355 | 0.92% [0.67, 1.27] | 0.31% [0.18, 0.54] |
| Benezit Dictionary of Artists (the lexicon, all editions) (alt. for Benezit Dictionary of Artists) | Q2929945 | full | 107 | 1 | 1 | 76 / 30 | 0.93% [0.17, 5.10] | 0.93% [0.17, 5.10] |
| Dictionary of National Biography (original DNB, not ODNB) (alt. for Oxford Dictionary of National Biography) | Q1210343 | full | 249 | 3 | 0 | 230 / 16 | 1.20% [0.41, 3.48] | 0.00% [0.00, 1.52] |
| Biografický slovník českých zemí (book edition 2004–) (alt. for Biographical Dictionary of the Czech Lands) | Q121944199 | full | 0 | 0 | 0 | 0 / 0 | – – | – – |
| FamilySearch Family Tree (alt. for FamilySearch) | Q94509406 | full | 1,951 | 6 | 4 | 1,654 / 291 | 0.31% [0.14, 0.67] | 0.21% [0.08, 0.53] |
| FamilySearch Historical Records (alt. for FamilySearch) | Q94420095 | full | 894 | 1 | 0 | 763 / 130 | 0.11% [0.02, 0.63] | 0.00% [0.00, 0.43] |

## Counting modes

1. **full** — exact count with the query below (statement level: `COUNT(DISTINCT ?st)`, so a statement with two S-references counts once).
2. **stmt-sample** (statement-IRI hash sampling) — used when the full count timed out (60 s). Statement IRIs end in a GUID generated at statement creation (effectively random hex), so restricting to statements whose lower-cased IRI ends in a given hex digit is a uniform 1/16 sample of statements, independent of rank. Several digit shards were run and summed; the deprecation rate is computed on the sampled statements, and population totals are scaled by 1/fraction.
3. **person-sample** — used when even 1/16 and 1/256 statement-hash shards timed out (the cost is dominated by enumerating every reference node with `pr:P248 wd:S`, which the IRI filter does not reduce). Instead we enumerate persons carrying S's identifier property at any rank (GND ID P227, NKC ID P691, VIAF ID P214), keep those whose QID ends in a given two-digit decimal suffix (≈1/100 each; QID final digits are sequential, not hashed, but are not expected to correlate with rank), and count **all** their qualifying P569 statements (forced join order via `hint:Query hint:optimizer "None"`).
   - Validation on LoC (full count available): person-sample via LCCN P244, QID suffix `7` (≈1/10), found 4,695 statements (`raw/pers_Q13219454_P244_7.json`) (×10 ≈ 46,950 vs. exact 46,979, i.e. ~100% coverage) with 18 deprecated (rate 0.38% vs. exact 0.56%; within sampling noise but on the low side). Possible bias: persons whose identifier was removed entirely (e.g. after a conflation fix, which could also deprecate a date) are missed, so person-sampled rates may be slightly low.

Sampled sources in this run:

- **The Peerage** (Q21401824): sampled_statements, shards `0, 2` → sample fraction 0.125; 37,585 statements in sample (34 deprecated); scaled population ≈ 300,680 statements.
- **Integrated Authority File (GND)** (Q36578): sampled_persons, shards `14, 25, 37, 48` → sample fraction 0.04; 46,075 statements in sample (50 deprecated); scaled population ≈ 1,151,875 statements.
- **Bibliothèque nationale de France (BnF authorities)** (Q19938912): sampled_statements, shards `0, 3` → sample fraction 0.125; 23,101 statements in sample (110 deprecated); scaled population ≈ 184,808 statements.
- **Virtual International Authority File (VIAF)** (Q54919): sampled_persons, shards `37, 48, 61` → sample fraction 0.03; 1,689 statements in sample (6 deprecated); scaled population ≈ 56,300 statements.
- **RKDartists** (Q17299517): sampled_statements, shards `0, 2, 3` → sample fraction 0.1875; 14,099 statements in sample (63 deprecated); scaled population ≈ 75,195 statements.
- **Czech National Authority Database (NKC)** (Q13550863): sampled_persons, shards `03, 14, 25, 37, 48, 59, 61, 72, 86, 90` → sample fraction 0.1; 36,923 statements in sample (77 deprecated); scaled population ≈ 369,230 statements.

WDQS was heavily loaded during the run, and many shards timed out (all attempts, including failures, are in `raw/` and `raw/failed_attempts/`; logs in `raw/batch2.log`, `raw/retry.log`). Shards that timed out were retried once (except VIAF suffixes 86/90, and 72 whose retry was interrupted, after the retries kept timing out); shards that still failed are simply absent from the sum (they are listed as failed in `raw/`). Since shards are defined by hash/QID suffix, dropping a shard does not bias the sample.

## Exact queries

Full count (`%QID%` = source):

```sparql
SELECT ?rank (COUNT(DISTINCT ?st) AS ?n) (COUNT(DISTINCT ?stR) AS ?nWithReason) WHERE {
  ?ref pr:P248 wd:%QID% .
  ?st prov:wasDerivedFrom ?ref .
  ?item p:P569 ?st .
  ?item wdt:P31 wd:Q5 .
  ?st wikibase:rank ?rank .
  OPTIONAL { ?st pq:P2241 ?reason . BIND(?st AS ?stR) }
} GROUP BY ?rank
```

Statement-hash sample (`%SUF%` = hex suffix, e.g. `0` = 1/16):

```sparql
SELECT ?rank (COUNT(DISTINCT ?st) AS ?n) (COUNT(DISTINCT ?stR) AS ?nWithReason) WHERE {
  ?ref pr:P248 wd:%QID% .
  ?st prov:wasDerivedFrom ?ref .
  FILTER(STRENDS(LCASE(STR(?st)), "%SUF%"))
  ?item p:P569 ?st .
  ?item wdt:P31 wd:Q5 .
  ?st wikibase:rank ?rank .
  OPTIONAL { ?st pq:P2241 ?reason . BIND(?st AS ?stR) }
} GROUP BY ?rank
```

Person-driven sample (`%IDPROP%` = identifier property, `%SUF%` = two-digit decimal QID suffix):

```sparql
SELECT ?rank (COUNT(DISTINCT ?st) AS ?n) (COUNT(DISTINCT ?stR) AS ?nWithReason) (COUNT(DISTINCT ?item) AS ?nItems) WHERE {
  hint:Query hint:optimizer "None" .
  { SELECT DISTINCT ?item WHERE { ?item p:%IDPROP% ?idst . FILTER(STRENDS(STR(?item), "%SUF%")) } }
  ?item p:P569 ?st .
  ?st prov:wasDerivedFrom ?ref .
  ?ref pr:P248 wd:%QID% .
  ?item wdt:P31 wd:Q5 .
  ?st wikibase:rank ?rank .
  OPTIONAL { ?st pq:P2241 ?reason . BIND(?st AS ?stR) }
} GROUP BY ?rank
```

Cross-check: an independent formulation (`FILTER EXISTS { ?st pq:P2241 ?r }` with rank fixed to deprecated, `raw/check_reason_Q2621214.rq`) gives 24 deprecated-with-reason Geni statements, identical to the OPTIONAL/BIND count.

`nWithReason` is only used for the deprecated rank (some normal/preferred statements also carry P2241 — notably 838 normal-rank and 150 preferred-rank Geni-referenced statements; these are recorded in `raw/` but not used).

## Caveats

- **This is a proxy, not accuracy.** A statement is deprecated only if an editor (or bot) noticed a problem and chose to deprecate rather than delete or simply add a better value. The rate therefore also reflects **editor attention** (well-watched topics get more scrutiny), **import practice** (sources bulk-imported by bots can contribute many rarely-reviewed statements, deflating the rate; sources added by hand to already-contested cases can inflate it), **deletion vs. deprecation habits** (many wrong values are removed outright and leave no trace), and **population differences** (sources covering pre-modern people, artists with uncertain dates, or genealogical records face intrinsically harder dates).
- Deprecated statements may still be sourced to a *correct* source when the error was in Wikidata's transcription or in a conflated item, and some sources are cited as the authority for *why* a claim is deprecated. Neither is separable here.
- The "with P2241 reason" variant is stricter but depends on whether editors bother to add a reason (we did not check how this varies across editors, tools, or time).
- Aggregator sources (VIAF, SNAC, CERL, Find a Grave) relay other sources' data; their rate is not purely their own.
- Some sources are cited under several items (e.g. BnF authorities vs. general catalog of BnF; FamilySearch vs. FamilySearch Family Tree / Historical Records; Benezit 2006 edition vs. the lexicon item; ODNB vs. original DNB). Only the primary QID's statements are in the main row.
- VIAF rests on a ≈3% person sample (1,689 statements, 6 deprecated), so its interval is wide.
- Small denominators (Biographical Dictionary of the Czech Lands: 81 statements; History of Parliament; FamilySearch) give wide intervals.
