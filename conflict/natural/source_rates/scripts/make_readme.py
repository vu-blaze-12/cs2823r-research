"""Build README.md from rates.json + query templates. Run from source_rates/."""
import json, glob
R = json.load(open("rates.json"))
T = {k: open(f"scripts/{k}.rq.tmpl").read().strip() for k in ["count_by_rank", "count_by_rank_sampled", "count_by_rank_persons"]}
allts = []
for f in glob.glob("raw/*.json"):
    try:
        r = json.load(open(f))
        if r.get("ok"): allts.append(r["utc_started"])
    except Exception: pass
first, last = min(allts), max(allts)

def pct(x): return "–" if x is None else f"{100*x:.2f}%"
def ci(c): return "–" if c[0] is None else f"[{100*c[0]:.2f}, {100*c[1]:.2f}]"
def row(e, name=None):
    c = e.get("counts")
    if not c: return f"| {name or e['source']} | {e['qid']} | failed | | | | | | |"
    mode = {"full": "full", "sampled_statements": f"stmt-sample {e['sample_fraction']:.4g}", "sampled_persons": f"person-sample {e['sample_fraction']:.4g} via {e.get('id_property')}"}[e["mode"]]
    est = f" (≈{e['estimated_population_total']:,} est.)" if e.get("estimated_population_total") else ""
    return (f"| {name or e['source']} | {e['qid']} | {mode} | {e['total']:,}{est} | {c['deprecated']} | {c['deprecated_with_reason']} | "
            f"{c['normal']:,} / {c['preferred']:,} | {pct(e['deprecation_rate'])} {ci(e['deprecation_rate_wilson95'])} | "
            f"{pct(e['deprecation_with_reason_rate'])} {ci(e['deprecation_with_reason_rate_wilson95'])} |")

hdr = "| source | QID | counting | statements counted | deprecated | dep. w/ P2241 | normal / preferred | dep. rate [Wilson 95%] | dep.-with-reason rate [95%] |\n|---|---|---|---|---|---|---|---|---|"
main = "\n".join(row(e) for e in R["sources"])
alts = "\n".join(row(a, f"{a['label']} (alt. for {e['source']})") for e in R["sources"] for a in e["alternate_qids"])
sampled = [e for e in R["sources"] if e["mode"].startswith("sampled")]
samp_lines = "\n".join(f"- **{e['source']}** ({e['qid']}): {e['mode']}, shards `{', '.join(e['shards'])}` → sample fraction {e['sample_fraction']:.4g}; {e['total']:,} statements in sample ({e['counts']['deprecated']} deprecated); scaled population ≈ {e['estimated_population_total']:,} statements." for e in sampled)

V = json.load(open("raw/pers_Q13219454_P244_7.json"))
vc = {b["rank"]["value"].rsplit("#",1)[1]: int(b["n"]["value"]) for b in V["result"]["results"]["bindings"]}
lf = next(e for e in R["sources"] if e["qid"] == "Q13219454")

open("README.md", "w").write(f"""# Empirical reliability proxy for reference sources (Wikidata deprecation rates)

For each source S, we count **date-of-birth (P569) statements on humans** (`wdt:P31 wd:Q5`) that carry at least one reference with **stated in (pr:P248) = S**, split by statement rank, and report the **deprecation rate** = deprecated / (deprecated + normal + preferred), plus the stricter variant counting only deprecated statements that carry a **reason for deprecated rank (pq:P2241)** qualifier. 95% intervals are Wilson score intervals on the (sample) counts.

Files: `rates.json` (all numbers, per-source mode, shards, query timestamps; alternate QIDs nested under each source), `raw/*.rq` + `raw/*.json` (every query sent and its raw WDQS response, including failed/timeout attempts), `scripts/` (`sparql.py` curl driver, `run_full.sh`, `run_sampled.sh`, `run_persons.sh`, `run_batch2.sh`, `run_retry.sh`, `aggregate.py`, `make_readme.py`).

## Provenance

- Endpoint `https://query.wikidata.org/sparql` (WDQS, main graph), HTTP GET via `curl`, User-Agent `cs2823r-research-bot/0.1 (academic project)`, 70 s client timeout (server limit 60 s), ≥4 s pause between queries, exponential back-off on HTTP 429. (POST requests were rate-limited with `retry-after: 1000`, so all counted queries used GET.)
- Successful queries ran between **{first}** and **{last}** (UTC); each query's own timestamp is in `rates.json` (`queries_utc`) and `raw/*.json`. Wikidata is live data; re-running will give slightly different numbers.
- QIDs were found with `wbsearchentities` (English label search) on 2026-11-23. Where label search returned several plausible items, the item matching the named work was used as primary and the others were also counted and reported as alternates (they are *not* pooled).

## Results

{hdr}
{main}

Alternate / related QIDs (counted with the same method, not merged into the rows above):

{hdr}
{alts}

## Counting modes

1. **full** — exact count with the query below (statement level: `COUNT(DISTINCT ?st)`, so a statement with two S-references counts once).
2. **stmt-sample** (statement-IRI hash sampling) — used when the full count timed out (60 s). Statement IRIs end in a GUID generated at statement creation (effectively random hex), so restricting to statements whose lower-cased IRI ends in a given hex digit is a uniform 1/16 sample of statements, independent of rank. Several digit shards were run and summed; the deprecation rate is computed on the sampled statements, and population totals are scaled by 1/fraction.
3. **person-sample** — used when even 1/16 and 1/256 statement-hash shards timed out (the cost is dominated by enumerating every reference node with `pr:P248 wd:S`, which the IRI filter does not reduce). Instead we enumerate persons carrying S's identifier property at any rank (GND ID P227, NKC ID P691, VIAF ID P214), keep those whose QID ends in a given two-digit decimal suffix (≈1/100 each; QID final digits are sequential, not hashed, but are not expected to correlate with rank), and count **all** their qualifying P569 statements (forced join order via `hint:Query hint:optimizer "None"`).
   - Validation on LoC (full count available): person-sample via LCCN P244, QID suffix `7` (≈1/10), found {sum(vc.values()):,} statements (`raw/pers_Q13219454_P244_7.json`) (×10 ≈ {10*sum(vc.values()):,} vs. exact {lf['total']:,}, i.e. ~100% coverage) with {vc.get('DeprecatedRank',0)} deprecated (rate {100*vc.get('DeprecatedRank',0)/sum(vc.values()):.2f}% vs. exact {100*lf['deprecation_rate']:.2f}%; within sampling noise but on the low side). Possible bias: persons whose identifier was removed entirely (e.g. after a conflation fix, which could also deprecate a date) are missed, so person-sampled rates may be slightly low.

Sampled sources in this run:

{samp_lines}

WDQS was heavily loaded during the run, and many shards timed out (all attempts, including failures, are in `raw/` and `raw/failed_attempts/`; logs in `raw/batch2.log`, `raw/retry.log`). Shards that timed out were retried once (except VIAF suffixes 86/90, and 72 whose retry was interrupted, after the retries kept timing out); shards that still failed are simply absent from the sum (they are listed as failed in `raw/`). Since shards are defined by hash/QID suffix, dropping a shard does not bias the sample.

## Exact queries

Full count (`%QID%` = source):

```sparql
{T['count_by_rank']}
```

Statement-hash sample (`%SUF%` = hex suffix, e.g. `0` = 1/16):

```sparql
{T['count_by_rank_sampled']}
```

Person-driven sample (`%IDPROP%` = identifier property, `%SUF%` = two-digit decimal QID suffix):

```sparql
{T['count_by_rank_persons']}
```

Cross-check: an independent formulation (`FILTER EXISTS {{ ?st pq:P2241 ?r }}` with rank fixed to deprecated, `raw/check_reason_Q2621214.rq`) gives 24 deprecated-with-reason Geni statements, identical to the OPTIONAL/BIND count.

`nWithReason` is only used for the deprecated rank (some normal/preferred statements also carry P2241 — notably 838 normal-rank and 150 preferred-rank Geni-referenced statements; these are recorded in `raw/` but not used).

## Caveats

- **This is a proxy, not accuracy.** A statement is deprecated only if an editor (or bot) noticed a problem and chose to deprecate rather than delete or simply add a better value. The rate therefore also reflects **editor attention** (well-watched topics get more scrutiny), **import practice** (sources bulk-imported by bots can contribute many rarely-reviewed statements, deflating the rate; sources added by hand to already-contested cases can inflate it), **deletion vs. deprecation habits** (many wrong values are removed outright and leave no trace), and **population differences** (sources covering pre-modern people, artists with uncertain dates, or genealogical records face intrinsically harder dates).
- Deprecated statements may still be sourced to a *correct* source when the error was in Wikidata's transcription or in a conflated item, and some sources are cited as the authority for *why* a claim is deprecated. Neither is separable here.
- The "with P2241 reason" variant is stricter but depends on whether editors bother to add a reason (we did not check how this varies across editors, tools, or time).
- Aggregator sources (VIAF, SNAC, CERL, Find a Grave) relay other sources' data; their rate is not purely their own.
- Some sources are cited under several items (e.g. BnF authorities vs. general catalog of BnF; FamilySearch vs. FamilySearch Family Tree / Historical Records; Benezit 2006 edition vs. the lexicon item; ODNB vs. original DNB). Only the primary QID's statements are in the main row.
- VIAF rests on a ≈3% person sample (1,689 statements, 6 deprecated), so its interval is wide.
- Small denominators (Biographical Dictionary of the Czech Lands: 81 statements; History of Parliament; FamilySearch) give wide intervals.
""")
print("README written")
