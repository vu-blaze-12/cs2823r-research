# Natural conflicting birth-date claims from Wikidata

Real birth-date (P569) conflicts for humans in Wikidata, where at least one claim was **deprecated with a stated reason** (P2241) and its year differs from the accepted (non-deprecated) claim. Pure data extraction; no LLM was used to choose or edit any value.

## Files

| file | content |
|---|---|
| `raw_wikidata.json` | all 350 candidate persons, every P569 statement with value, precision, calendar, rank, P2241 reasons, references (P248 stated-in QIDs/labels, P854 URLs and their domains) |
| `conflicts.json` | the 60 persons that pass all filters, plus the per-step filter counts |
| `scripts/q1_candidates.rq`, `scripts/q2.rq` | the exact SPARQL (also reproduced below) |
| `scripts/cand.json`, `scripts/detail_rows.json` | the raw SPARQL responses |
| `scripts/fetch.py`, `scripts/build.py`, `scripts/make_readme_tables.py` | fetch, assemble/filter, and table scripts (run with `../.venv/bin/python`) |

## Query provenance

- Endpoint: `https://query.wikidata.org/sparql` (WDQS), called with `curl`, User-Agent `cs2823r-research-bot/0.1 (academic project)`, 1.5 s pause between requests.
- Candidate query run at **2026-11-23T03:10:50Z** (UTC). Detail queries finished at **2026-11-23T03:13:08Z** (9 batches of 40 QIDs; one batch was retried once after an HTTP 502).
- A `COUNT(DISTINCT ?item)` version of the candidate query timed out (60 s), so the size of the full population is unknown.

### Query 1: candidates

```sparql
SELECT DISTINCT ?item WHERE {
  ?st pq:P2241 ?reason .
  ?st wikibase:rank wikibase:DeprecatedRank .
  ?item p:P569 ?st .
  ?st psv:P569/wikibase:timeValue ?dv .
  ?item p:P569 ?st2 .
  ?st2 wikibase:rank ?r2 . FILTER(?r2 != wikibase:DeprecatedRank)
  ?st2 psv:P569/wikibase:timeValue ?av .
  FILTER(YEAR(?dv) != YEAR(?av))
  ?item wdt:P31 wd:Q5 .
} LIMIT 350
```

### Query 2: details (run per batch; `%VALUES%` replaced by 40 `wd:Q…` ids)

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

## Processing (scripts/build.py)

For each person:
- **Accepted statements** = the "truthy" ones: preferred-rank P569 statements if any exist, otherwise normal-rank ones (the same rule `wdt:P569` uses).
- **Conflicting deprecated statements** = deprecated rank, with ≥1 P2241 qualifier, whose year is not among the accepted years.
- Years are parsed from `wikibase:timeValue` (WDQS normalizes values to the proleptic Gregorian calendar; the original calendar model is kept in `calendar`).
- Labels are English, falling back to `mul`. When the label service returned only a bare QID (no label), the label is stored as `null` and the QID is listed under `stated_in_unlabeled_qids`; such sources do **not** count as having a stated-in label.
- `url_domains` / `url_domains_no_P248` give P854 reference-URL domains only for references that have no P248.

Filter steps (in order):
1. Candidates returned by Query 1 (`LIMIT 350`).
2. Verified: at least one reasoned deprecated year is not among the truthy years. 14 candidates drop here. Query 1 compares against *any* non-deprecated statement, including normal-rank ones that a preferred statement overrides.
3. `sitelinks <= 5`.
4. All accepted statements give the same year.
5. Accepted year in 1600–1999.
6. Accepted and conflicting deprecated values both have year precision or finer (precision ≥ 9). This removes, for example, decade-precision values, where a "year" comparison means nothing.
7. At least one stated-in (P248) label on a conflicting deprecated claim **and** on an accepted claim. In `conflicts.json`, `conflicting_deprecated_ids` is cut down to the deprecated claims that have a P248 label.

Extra fields in `conflicts.json`: `year_gap_min` (smallest |deprecated − accepted| year gap) and `flag_calendar_or_style_edge`.

## Results

### Filter counts

| step | persons |
|---|---|
| candidates returned by query (LIMIT 350) | 350 |
| verified: reasoned deprecated year not among accepted (truthy) years | 336 |
| sitelinks <= 5 | 234 |
| single unambiguous accepted year | 232 |
| accepted year in 1600-1999 | 129 |
| accepted and conflicting deprecated values both at year precision or finer (>=9) | 112 |
| stated-in (P248) source on both a conflicting deprecated claim and an accepted claim | 60 |

### Deprecation reasons (P2241) -- All verified conflicts (n=336)

Counted per conflicting deprecated statement.

| reason | n |
|---|---|
| error in referenced source or sources | 100 |
| work period dates imported or interpreted as birth/death dates | 38 |
| cannot be confirmed by other sources | 37 |
| incorrect value | 37 |
| imprecise or incorrect values should be deprecated but not deleted | 18 |
| superseded by later scholarship or research | 13 |
| not been able to confirm this claim | 11 |
| implausibility | 10 |
| misprint | 8 |
| typographical error | 8 |
| imprecise value | 8 |
| explicitly designated as wrong in other source | 8 |
| source known to be unreliable | 7 |
| item/value with less precision and/or accuracy | 6 |
| refers to different person | 5 |

### Top stated-in (P248) sources -- All verified conflicts (n=336)

Counted once per statement citing the source.

**Deprecated (conflicting) claims**

| source | n |
|---|---|
| Integrated Authority File | 20 |
| The Peerage | 18 |
| CERL Thesaurus | 16 |
| BnF authorities | 13 |
| Czech National Authority Database | 12 |
| Virtual International Authority File | 11 |
| SNAC | 9 |
| RKDartists | 8 |
| Benezit Dictionary of Artists | 6 |
| Dizionario Biografico degli Italiani | 5 |
| Artnet | 5 |
| OpenData BNP | 5 |
| Trove | 5 |
| opac.vatlib.it | 5 |
| MAK | 5 |

**Accepted claims**

| source | n |
|---|---|
| BnF authorities | 35 |
| Integrated Authority File | 33 |
| RKDartists | 13 |
| Dizionario Biografico degli Italiani | 12 |
| SNAC | 10 |
| The History of Parliament | 10 |
| Encyclopædia Britannica Online | 8 |
| IdRef | 8 |
| The Peerage | 6 |
| Spanish Biographical Dictionary | 5 |
| Czech National Authority Database | 5 |
| NUKAT | 5 |
| Oxford Dictionary of National Biography | 5 |
| Artists of the World Online | 5 |
| MAK | 5 |

### Reference-URL domains on statements with no P248 -- All verified conflicts (n=336)

**Deprecated**

| domain | n |
|---|---|
| emp-web-84.zetcom.ch | 3 |
| biografiasyvidas.com | 2 |
| digitale.beic.it | 2 |
| koninklijkeverzamelingen.nl | 2 |
| mesoweb.com | 1 |
| catholicreadings.org | 1 |
| stgracechurch.com | 1 |
| thesaurus.cerl.org | 1 |

**Accepted**

| domain | n |
|---|---|
| britannica.com | 2 |
| academia.edu | 2 |
| ge.ch | 2 |
| tti.abtk.hu | 1 |
| designhistory.nl | 1 |
| ss-yawa.sakura.ne.jp | 1 |
| ecured.cu | 1 |
| prestomusic.com | 1 |

### Deprecation reasons (P2241) -- Final filtered set, conflicts.json (n=60)

Counted per conflicting deprecated statement.

| reason | n |
|---|---|
| error in referenced source or sources | 29 |
| incorrect value | 6 |
| typographical error | 4 |
| work period dates imported or interpreted as birth/death dates | 4 |
| implausibility | 3 |
| obsolete | 3 |
| explicitly designated as wrong in other source | 3 |
| cannot be confirmed by other sources | 2 |
| Old Style and New Style dates | 2 |
| baptism date imported or interpreted as birth date | 1 |
| refers to different person | 1 |
| error | 1 |
| source known to be unreliable | 1 |
| superseded by later scholarship or research | 1 |
| imprecise or incorrect values should be deprecated but not deleted | 1 |

### Top stated-in (P248) sources -- Final filtered set, conflicts.json (n=60)

Counted once per statement citing the source.

**Deprecated (conflicting) claims**

| source | n |
|---|---|
| The Peerage | 10 |
| CERL Thesaurus | 8 |
| Integrated Authority File | 4 |
| Czech National Authority Database | 3 |
| Dizionario Biografico degli Italiani | 3 |
| Benezit Dictionary of Artists | 3 |
| National Library of Israel Names and Subjects Authority File | 2 |
| Open Library | 2 |
| Web umenia | 2 |
| World Biographical Information System Online | 2 |
| Union List of Artist Names | 2 |
| Kindred Britain | 2 |
| RKDartists | 2 |
| regional database of the Pilsen City Library | 1 |
| Documentation of Jewish cemeteries in Moravia and Silesia | 1 |

**Accepted claims**

| source | n |
|---|---|
| BnF authorities | 8 |
| Integrated Authority File | 4 |
| SNAC | 3 |
| Dizionario Biografico degli Italiani | 3 |
| WikiTree | 3 |
| PIM authority | 3 |
| Czech National Authority Database | 2 |
| CERL Thesaurus | 2 |
| Data Collection of the Hungarian Peerage | 2 |
| SIKART | 2 |
| Trove | 2 |
| regional database of the Pilsen City Library | 1 |
| BillionGraves | 1 |
| Open Library | 1 |
| regional database of the  Research Library in Hradec Králové | 1 |

### Reference-URL domains on statements with no P248 -- Final filtered set, conflicts.json (n=60)

**Deprecated**

| domain | n |
|---|---|
| nationaltrustcollections.org.uk | 1 |
| geni.com | 1 |

**Accepted**

| domain | n |
|---|---|

### Final set: other descriptives

- Sitelinks: {0: 29, 1: 6, 2: 5, 3: 11, 4: 1, 5: 8}
- Accepted birth year by half-century: {1600: 16, 1650: 17, 1700: 15, 1750: 5, 1800: 1, 1850: 1, 1900: 2, 1950: 3}
- Minimum |deprecated year - accepted year|: 1 yr: 13, 2-5 yr: 8, 6-20 yr: 17, 21-100 yr: 15, >100 yr: 7
- `flag_calendar_or_style_edge` (1-year gap plus Julian calendar / Old-Style reason / accepted date in Dec-Mar): 6


## Caveats

- **Wikidata's accepted value is a proxy for truth, not ground truth.** Ranks are set by volunteer editors. The "accepted" date can itself be wrong, and the deprecated date is sometimes the better-supported one (a reason like "cannot be confirmed by other sources" is a weak judgement).
- **The candidate sample is not random.** It is the first 350 rows of Query 1 in whatever order the query engine produced. The sample is heavily skewed toward early-modern people: 48 of the 60 final persons have an accepted birth year before 1750, and only 5 were born after 1900. The 1600–1999 filter removed many pre-1600 people. A larger or stratified pull (for example, adding the sitelinks and year filters to Query 1 directly, or paginating by birth year) would be needed for a balanced set.
- **Calendar and dating-style artifacts.** Many early-modern conflicts are 1-year gaps. These can come from Julian/Gregorian conversion (WDQS converts Julian-model dates, so a late-December Julian date moves to the next Gregorian year), Old Style/New Style year starts (25 March), or baptism versus birth dates. These are flagged in `flag_calendar_or_style_edge` (6 persons), but the flag is a heuristic.
- **Some deprecated values are obvious data-entry errors** rather than plausible competing claims (for example, year 26, 1043, or 1096 for people born in the 20th century). These are "conflicts" a model can resolve by plausibility alone, so you may want to filter them out by `year_gap_min`.
- **Source counts are per statement**, not per reference. Several references often cite the same aggregator (VIAF, GND/Integrated Authority File, BnF, CERL), and those aggregators often copy each other, so the sources on the two sides are not independent.
- Sitelinks ≤ 5 limits, but does not remove, the chance that a model has memorized the person. Labels and descriptions are the English (or `mul`) ones at query time.
- Wikidata changes continuously, so re-running the queries will give different results.
