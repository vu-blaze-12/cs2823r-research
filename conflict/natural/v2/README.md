# Natural birth-date conflicts from Wikidata, v2 (all 100 QID shards)

This is a larger, unbiased version of `../raw_wikidata.json` / `../conflicts.json`. The population is the same as v1: humans (`wdt:P31 wd:Q5`) with at least one **deprecated** P569 (date of birth) statement that has a reason-for-deprecated-rank qualifier (`pq:P2241`), and at least one non-deprecated P569 statement whose year differs from it. The per-statement fields, the record logic and the original filters are copied unchanged from `../scripts/build.py`. Two new filters were added. No LLM chose, edited or judged any value. The v1 files were not modified.

## Files

| file | content |
|---|---|
| `raw.json` | all 3,400 candidates, with the same per-person and per-statement fields as `../raw_wikidata.json`, plus `shard_qid_mod_100`. Top-level keys record query times, seed, shard order and shards sampled. |
| `conflicts.json` | the 603 persons that pass every filter. Same record schema as `../conflicts.json` (plus `shard_qid_mod_100`), with `filters` = per-step counts. |
| `scripts/q1_shard_template.rq` | candidate query; `%SUFFIXES%` is replaced by the two-digit shard suffixes |
| `scripts/q2_details.rq` | detail query, byte-identical to `../scripts/q2.rq` |
| `scripts/fetch_candidates.py`, `scripts/shard_log.json`, `scripts/fetch_candidates.log` | sharded candidate pull, per-shard QID lists, every query attempt with its HTTP status |
| `scripts/fetch_details.py`, `scripts/detail_batches.json`, `scripts/fetch_details.log` | detail pull (85 batches of 40 QIDs) and the raw SPARQL bindings per batch |
| `scripts/build_v2.py`, `scripts/make_readme_tables.py`, `scripts/readme_tables.md` | assembly, filters and tables (any `python3` works; standard library only) |

## Sampling frame and coverage

- **Shards.** Shard *k* (0–99) is the set of items whose QID number mod 100 = *k*, which means the item IRI ends in the two digits of *k*. Every human QID has at least 2 digits, so the 100 shards partition the population. The last two digits of a QID are unrelated to when an item was created and to the query engine's row order, so each shard is an approximately random 1% subsample.
- **Order.** Shards were visited in a seeded random order (`random.Random(2823).shuffle(list(range(100)))`, Python 3):
  `[49, 70, 41, 6, 76, 16, 38, 4, 81, 35, 23, 64, 95, 55, 0, 20, 84, 72, 91, 37, 89, 88, 17, 3, 99, 61, 56, 58, 69, 48, 1, 87, 54, 77, 79, 22, 19, 53, 5, 96, 57, 65, 67, 44, 85, 26, 33, 11, 75, 98, 71, 24, 93, 92, 43, 90, 32, 31, 78, 82, 15, 2, 47, 80, 74, 7, 73, 63, 18, 25, 46, 8, 14, 42, 13, 62, 29, 45, 51, 9, 21, 66, 94, 39, 30, 12, 83, 40, 27, 97, 60, 86, 50, 59, 34, 28, 52, 10, 68, 36]`.
- **Coverage: all 100 shards = 100% of the population** as it stood in WDQS at query time. The plan was to stop at ≥1,500 candidates. Each 10-shard query took about 20–40 s, so the full census fit easily within the time budget, and a census has no sampling error. Total: **3,400 candidates** (per-shard sizes 19–52, mean 34). All 350 v1 candidates are among them.
- **If you want a random sample instead.** Take the first *n* shards in the order above. Each record stores `shard_qid_mod_100`. The first 44 shards give 1,530 candidates.
- **Population size checks.** `COUNT(*)` of `?st pq:P2241 ?reason . ?item p:P569 ?st` (all ranks) gave 10,289 rows. A deprecated-rank-only count gave 8,384 (`?st, ?reason`) rows. Both ran at about 2026-11-23T05:00Z.

## Query provenance

- Endpoint `https://query.wikidata.org/sparql`, called with `curl`, `--max-time 60`, User-Agent `cs2823r-research-bot/0.1 (academic project)`. There is a 1.5 s pause after every request.
- **Candidate queries: 2026-11-23T05:03:02Z – 05:12:55Z (UTC).** 10 shards per query. If a query timed out, it was retried once, split into two 5-shard queries. One half (shards 15, 02, 47, 80, 74) then returned HTTP 502, and it was re-run successfully at 05:12:55Z.
- **Detail queries: 2026-11-23T05:13:13Z – 05:20:51Z (UTC).** 85 batches of 40 QIDs, in shard order. One batch got HTTP 429 and succeeded on its single retry. Every candidate returned detail rows.

### Candidate query (template)

`hint:Query hint:optimizer "None"` forces the written join order: start from the P2241 qualifiers (about 10k), then apply the shard filter. Without it, the unsharded v1 query timed out on `COUNT`. The logical conditions are the same as v1 Query 1, with no `LIMIT`.

```sparql
SELECT DISTINCT ?item WHERE {
  hint:Query hint:optimizer "None" .
  ?st pq:P2241 ?reason .
  ?item p:P569 ?st .
  FILTER(SUBSTR(STR(?item), STRLEN(STR(?item))-1) IN (%SUFFIXES%))
  ?st wikibase:rank wikibase:DeprecatedRank .
  ?st psv:P569/wikibase:timeValue ?dv .
  ?item p:P569 ?st2 .
  ?st2 wikibase:rank ?r2 . FILTER(?r2 != wikibase:DeprecatedRank)
  ?st2 psv:P569/wikibase:timeValue ?av .
  FILTER(YEAR(?dv) != YEAR(?av))
  ?item wdt:P31 wd:Q5 .
}
```

Example: `%SUFFIXES%` = `"49", "70", "41", "06", "76", "16", "38", "04", "81", "35"`.

### Candidate query log

| start (UTC) | shards | HTTP | items |
|---|---|---|---|
| 2026-11-23T05:03:02Z | 49, 70, 41, 06, 76, 16, 38, 04, 81, 35 | 200 | 386 |
| 2026-11-23T05:03:39Z | 23, 64, 95, 55, 00, 20, 84, 72, 91, 37 | 000 | failed |
| 2026-11-23T05:04:41Z | 23, 64, 95, 55, 00 | 200 | 177 |
| 2026-11-23T05:05:09Z | 20, 84, 72, 91, 37 | 200 | 146 |
| 2026-11-23T05:05:47Z | 89, 88, 17, 03, 99, 61, 56, 58, 69, 48 | 000 | failed |
| 2026-11-23T05:06:48Z | 89, 88, 17, 03, 99 | 200 | 145 |
| 2026-11-23T05:07:18Z | 61, 56, 58, 69, 48 | 200 | 172 |
| 2026-11-23T05:08:07Z | 01, 87, 54, 77, 79, 22, 19, 53, 05, 96 | 200 | 362 |
| 2026-11-23T05:09:06Z | 57, 65, 67, 44, 85, 26, 33, 11, 75, 98 | 200 | 347 |
| 2026-11-23T05:09:28Z | 71, 24, 93, 92, 43, 90, 32, 31, 78, 82 | 200 | 333 |
| 2026-11-23T05:09:45Z | 15, 02, 47, 80, 74, 07, 73, 63, 18, 25 | 000 | failed |
| 2026-11-23T05:10:47Z | 15, 02, 47, 80, 74 | 502 | failed |
| 2026-11-23T05:11:23Z | 07, 73, 63, 18, 25 | 200 | 181 |
| 2026-11-23T05:12:08Z | 46, 08, 14, 42, 13, 62, 29, 45, 51, 09 | 200 | 330 |
| 2026-11-23T05:12:19Z | 21, 66, 94, 39, 30, 12, 83, 40, 27, 97 | 200 | 329 |
| 2026-11-23T05:12:29Z | 60, 86, 50, 59, 34, 28, 52, 10, 68, 36 | 200 | 321 |
| 2026-11-23T05:12:55Z | 15, 02, 47, 80, 74 | 200 | 171 |

("000" = curl 60 s timeout.)

### Detail query (`%VALUES%` replaced by 40 `wd:Q…` ids)

```sparql
SELECT ?item ?itemLabel ?itemDescription ?sitelinks ?st ?rank ?time ?prec ?cal ?reason ?reasonLabel ?ref ?statedIn ?statedInLabel ?refURL WHERE {
  VALUES ?item { %VALUES% }
  ?item wikibase:sitelinks ?sitelinks .
  ?item p:P569 ?st .
  ?st wikibase:rank ?rank .
  OPTIONAL { ?st psv:P569 ?v . ?v wikibase:timeValue ?time ; wikibase:timePrecision ?prec ; wikibase:timeCalendarModel ?cal . }
  OPTIONAL { ?st pq:P2241 ?reason . }
  OPTIONAL { ?st prov:wasDerivedFrom ?ref .
             OPTIONAL { ?ref pr:P248 ?statedIn . }
             OPTIONAL { ?ref pr:P854 ?refURL . } }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,mul". }
}
```

## Processing and filters (scripts/build_v2.py)

Record construction is the same as v1. Accepted statements are the truthy ones: preferred-rank if any exist, otherwise normal-rank. Conflicting deprecated statements are deprecated-rank statements that have at least one P2241 reason and a year that is not among the accepted years. Stated-in labels are English, falling back to `mul`. A source whose label came back as a bare QID counts as unlabeled.

Filter steps, applied in order:
1. Candidates (all 100 shards).
2. Verified: a reasoned deprecated year is not among the truthy years.
3. `sitelinks <= 5`.
4. A single accepted year.
5. Accepted year in 1600–1999.
6. **NEW:** accepted year < 1900.
7. **NEW:** *every* conflicting deprecated statement from step 2 has a year in 1600–1999. This is checked before the precision and P248 cut-downs, so a person is dropped if any one of their reasoned conflicting deprecated values is outside the range (for example, an obvious typo like year 26), even if that value would have been cut later.
8. Accepted and conflicting deprecated values both have year precision or finer (≥ 9). Conflicting ids with precision below year are dropped.
9. At least one stated-in (P248) label on a conflicting deprecated claim **and** on an accepted claim. In `conflicts.json`, `conflicting_deprecated_ids` is cut down to the deprecated claims that have a P248 label.

`year_gap_min` and `flag_calendar_or_style_edge` are computed as in v1.

**Consistency with v1.** Of the 60 v1 final persons, 54 also satisfy the two new year filters, and all 54 are in v2 `conflicts.json`.

## Results

### Filter counts

| step | persons |
|---|---|
| candidates returned by sharded query (100/100 shards), with detail rows | 3400 |
| verified: reasoned deprecated year not among accepted (truthy) years | 3347 |
| sitelinks <= 5 | 2695 |
| single unambiguous accepted year | 2675 |
| accepted year in 1600-1999 | 2530 |
| NEW: accepted year < 1900 | 1121 |
| NEW: all conflicting deprecated years in 1600-1999 (checked on every reasoned deprecated statement whose year differs, before the precision/P248 cut-downs) | 1102 |
| accepted and conflicting deprecated values both at year precision or finer (>=9) | 1073 |
| stated-in (P248) source on both a conflicting deprecated claim and an accepted claim | 603 |

### Deprecation reasons (P2241) -- All verified conflicts (n=3347)

Counted per conflicting deprecated statement.

| reason | n |
|---|---|
| error in referenced source or sources | 1239 |
| incorrect value | 712 |
| cannot be confirmed by other sources | 297 |
| source known to be unreliable | 160 |
| implausibility | 146 |
| refers to different person | 134 |
| typographical error | 73 |
| imprecise or incorrect values should be deprecated but not deleted | 72 |
| uncitedness | 72 |
| error | 55 |
| not been able to confirm this claim | 52 |
| item/value with less precision and/or accuracy | 49 |
| misinformation | 48 |
| work period dates imported or interpreted as birth/death dates | 47 |
| misprint | 36 |

### Top stated-in (P248) sources -- All verified conflicts (n=3347)

Counted once per statement citing the source.

**Deprecated (conflicting) claims**

| source | n |
|---|---|
| Czech National Authority Database | 199 |
| French National Directory of Representatives, 9 April 2019 | 183 |
| BnF authorities | 125 |
| Integrated Authority File | 124 |
| Track and Field Statistics | 94 |
| The Peerage | 89 |
| IMDb | 79 |
| The Fine Art Archive | 58 |
| RKDartists | 58 |
| World Athletics database | 58 |
| Catalog of the German National Library | 55 |
| Library of Congress Authorities | 50 |
| SNAC | 48 |
| Virtual International Authority File | 46 |
| NUKAT | 42 |

**Accepted claims**

| source | n |
|---|---|
| BnF authorities | 185 |
| Integrated Authority File | 183 |
| French National Directory of Representatives, 13 July 2020 | 175 |
| World Athletics database | 122 |
| Czech National Authority Database | 119 |
| SNAC | 95 |
| Find a Grave | 89 |
| Olympedia | 84 |
| IMDb | 73 |
| RKDartists | 66 |
| Library of Congress Authorities | 52 |
| Great Norwegian Encyclopedia | 46 |
| InterSportStats | 42 |
| Oxford Dictionary of National Biography | 42 |
| FamilySearch Family Tree | 41 |

### Reference-URL domains on statements with no P248 -- All verified conflicts (n=3347)

**Deprecated**

| domain | n |
|---|---|
| atfs.org | 12 |
| trackandfieldnews.com | 11 |
| web.archive.org | 7 |
| digitale.beic.it | 6 |
| theguardian.com | 5 |
| alltime-athletics.com | 5 |
| victorianresearch.org | 4 |
| olympedia.org | 4 |

**Accepted**

| domain | n |
|---|---|
| familysearch.org | 35 |
| atfs.org | 22 |
| alltime-athletics.com | 16 |
| ge.ch | 14 |
| nytimes.com | 13 |
| winalltime.it | 9 |
| olympedia.org | 8 |
| web.archive.org | 8 |

### Deprecation reasons (P2241) -- Final filtered set, conflicts.json (n=603)

Counted per conflicting deprecated statement.

| reason | n |
|---|---|
| error in referenced source or sources | 271 |
| incorrect value | 127 |
| cannot be confirmed by other sources | 38 |
| typographical error | 36 |
| source known to be unreliable | 29 |
| implausibility | 20 |
| refers to different person | 15 |
| error | 12 |
| explicitly designated as wrong in other source | 12 |
| not confirmed by birth records | 12 |
| imprecise or incorrect values should be deprecated but not deleted | 9 |
| misprint | 6 |
| work period dates imported or interpreted as birth/death dates | 6 |
| anachronism | 5 |
| possibly invalid entry requiring further references | 4 |

### Top stated-in (P248) sources -- Final filtered set, conflicts.json (n=603)

Counted once per statement citing the source.

**Deprecated (conflicting) claims**

| source | n |
|---|---|
| Czech National Authority Database | 58 |
| The Peerage | 36 |
| BnF authorities | 35 |
| The Fine Art Archive | 31 |
| Integrated Authority File | 29 |
| RKDartists | 22 |
| CERL Thesaurus | 20 |
| Catalog of the German National Library | 19 |
| Benezit Dictionary of Artists | 14 |
| Find a Grave | 13 |
| NUKAT | 13 |
| REGO | 12 |
| Union List of Artist Names | 11 |
| opac.vatlib.it | 10 |
| Onze Musici (1898) | 9 |

**Accepted claims**

| source | n |
|---|---|
| Czech National Authority Database | 49 |
| BnF authorities | 33 |
| Integrated Authority File | 32 |
| Collection of Registry Books at Prague City Archives | 28 |
| RKDartists | 22 |
| FamilySearch Family Tree | 21 |
| birth certificate | 19 |
| Find a Grave | 19 |
| REGO | 15 |
| PIM authority | 14 |
| SNAC | 13 |
| Benezit Dictionary of Artists | 13 |
| Dizionario Biografico degli Italiani | 12 |
| Artists of the World Online | 12 |
| Oxford Dictionary of National Biography | 12 |

### Reference-URL domains on statements with no P248 -- Final filtered set, conflicts.json (n=603)

**Deprecated**

| domain | n |
|---|---|
| nationaltrustcollections.org.uk | 2 |
| geni.com | 1 |
| olympedia.org | 1 |
| teamgb.com | 1 |
| operone.de | 1 |
| oxfordreference.com | 1 |
| european-art.net | 1 |
| digi.ceskearchivy.cz | 1 |

**Accepted**

| domain | n |
|---|---|
| ge.ch | 5 |
| familysearch.org | 3 |
| arch-pavouk.cz | 2 |
| biography.hiu.cas.cz | 2 |
| theaterencyclopedie.nl | 2 |
| dla-marbach.de | 1 |
| hillfamilymd.org | 1 |
| archives.yvelines.fr:443 | 1 |

### Final set: other descriptives

- Sitelinks: {0: 225, 1: 120, 2: 104, 3: 78, 4: 44, 5: 32}
- Accepted birth year by half-century: {1600: 16, 1650: 20, 1700: 32, 1750: 72, 1800: 174, 1850: 289}
- Minimum |deprecated year - accepted year|: 1 yr: 148, 2-5 yr: 150, 6-20 yr: 158, 21-100 yr: 136, >100 yr: 11
- `flag_calendar_or_style_edge` (1-year gap plus Julian calendar / Old-Style reason / accepted date in Dec-Mar): 49


## Caveats

- **This is a census of a moving target.** It covers the WDQS state at 05:03–05:21Z on 2026-11-23. Edits made between the candidate and detail queries (about 10 minutes) are not reconciled. WDQS can also lag behind live Wikidata.
- **Step 2 drops 53 candidates.** The candidate query compares against *any* non-deprecated statement, including normal-rank statements that a preferred statement overrides. Step 2 uses the truthy rule instead.
- **The accepted value is Wikidata's editorial consensus, not ground truth.** Deprecation reasons like "cannot be confirmed by other sources" are weak judgements.
- **The full population is very different from the v1 first-350 rows.** It contains many modern people: athletes (World Athletics, Track and Field Statistics, Olympedia), French deputies (French National Directory of Representatives), and IMDb entries. The `< 1900` filter removes most of them: the count goes from 2,530 to 1,121. The final set leans toward the 19th century, with 463 of 603 born 1800–1899.
- **Calendar and Old-Style edge cases.** There are 148 persons with a 1-year minimum gap. 49 of them are flagged `flag_calendar_or_style_edge`, which is the same heuristic as v1.
- **Sources on the two sides are not independent.** Aggregators such as GND, BnF, VIAF and CERL copy each other. The same source can appear on both sides of a conflict, for example the Czech National Authority Database.
- Sitelinks ≤ 5 limits, but does not remove, the chance that a model has memorized the person.
