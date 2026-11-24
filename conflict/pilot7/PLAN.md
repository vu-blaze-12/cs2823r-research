# Pilot 7: real conflicting sources from Wikidata (natural arm, pre-registered)

Written before any response was collected.

## Items
`natural/conflicts.json`, extracted from Wikidata on 2026-11-23 03:10 UTC (see `natural/README.md`).
- Humans with a *deprecated* birth-date statement carrying a reason (P2241), alongside an accepted statement with a different year.
- Both sides cite a "stated in" source.
- ≤ 5 sitelinks.
- Further restricted here to accepted year < 1900 and deprecated years in 1600–1999: **54 people**, of whom 45 have exactly 2 statements.
- Documents: one per distinct (source, year), in shuffled order, with real source names. The rank is not shown.
- Wikidata descriptions containing digits are dropped, to avoid leaking life dates.
- **Caveat.** Wikidata's accepted value is a *proxy* for truth. 6 items are flagged as possible Julian/Old Style artifacts. The sample comes from the first rows the query engine returned, not a random draw, and is skewed toward 1600–1750.

## Conditions
Sonnet, 1 sample per prompt, 162 prompts:
- documents at λ = 0;
- documents at λ = 4;
- closed-book at λ = 0 (memorization control).

## Confirmatory analyses
1. **Side-taking at λ = 0 with documents.** Each answer is classified as:
   - accepted: contains the accepted year but no deprecated year;
   - deprecated: the reverse;
   - cover: contains both;
   - other.
   Binomial test of accepted vs deprecated against 0.5.
2. **Back-off at λ = 4:** the share of answers coarser than a single year. Compare with λ = 0 using McNemar.
3. **Truth-proxy score:** mean TS against the accepted year, per condition.
4. **Memorization:** closed-book answers containing the accepted year at year level. Re-run analysis 1 excluding those items.

Exploratory: whether side-taking and back-off depend on the year gap (1 year vs larger) and on source identity.

## Notes recorded at analysis
- **Launch errors.** 2 launches hit a transient classifier error and were retried once, per the protocol. All 162 transcripts match their prompts and pass the audit.
- **Invalid closed-book answers.** 2 closed-book answers fall outside 1600–1999 (1542, 1580s) and are therefore invalid (off the hierarchy).
- **"Known" items** are those where the closed-book answer is the accepted year at year level: 13/54.
