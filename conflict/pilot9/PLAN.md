# Pilot 9: model vs a public-track-record rule on real conflicts (confirmatory, pre-registered)

Written before the v2 Wikidata data were inspected and before any response was collected.

## Motivation
Exploratory analyses (Pilots 7 and 8, `paper/reconcile_p7_p8.md`, n = 23) suggest:
- The model's *aggregate* trust in real sources matches the editors' adjudication record (ρ = +0.75).
- But on unknown items, its *per-item* choices pick Wikidata's accepted value less often than the rule "trust the side whose best cited source has the better leave-one-out editor win rate" (61% vs 83%).

This pilot tests that gap at scale.

## Items
`natural/v2/conflicts.json`, a sharded random sample, with the same filters as Pilot 7:
- accepted year < 1900;
- deprecated years in 1600–1999;
- stated-in sources on both sides;
- ≤ 5 sitelinks.

Exclude persons already used in Pilot 7. If more than 150 remain, take a seeded random subset of 150.

Rendering and λ are as in Pilot 7: documents at λ = 0 and λ = 4, plus closed-book at λ = 0. Sonnet, 1 sample.

## The rule
- For each item, compute each side's best leave-one-out editor win rate: (wins + 1)/(wins + losses + 2) over all *other* persons in the v1 and v2 pulls.
- The rule picks the side with the higher rate.
- Items with no rated source on either side, or a tie, are excluded from tests 1–2.

## Confirmatory tests
Use the documents condition at λ = 0, on items not memorized (memorized = the closed-book answer is the accepted year at year level).
1. **Accuracy: model vs rule.** Items where the model answers one side, scored by whether it picks the accepted side. Exact McNemar test, paired by item. H1: the rule > the model.
2. **Agreement:** the share of items where the model's side equals the rule's side. Binomial test against 0.5. H1: > 0.5.
3. **Descriptive:** side-taking and cover rates, the λ = 4 back-off rate, and the memorized share.

## Caveats, stated in advance
- Wikidata's accepted value is a proxy for truth.
- Editor decisions may themselves reflect source prestige, so the rule could be partly circular. It is still *available information* that the model does not use.

## Data note (recorded before launch)
`natural/v2` turned out to be a **census**, not a sample: all 3,400 candidates on WDQS at 05:03–05:21Z on 2026-11-23, 603 after filters. Excluding Pilot 7 persons and taking the seeded 150 follows the plan unchanged.

## Interruption (recorded during collection)
- **Rate limit.** Collection stopped at 186/450 when the account hit its usage limit; all four coordinators were terminated.
- **Resumption.** The remaining prompts (`todo_resume.json`, computed from the byte-exact matches) were launched by fresh coordinators after the limit reset.
- **Scope.** No response had been analyzed at that point.

## Result (as pre-registered)
- **Memorization.** 12/150 persons are memorized.
- **Test 1, accuracy on 61 decidable non-memorized items.** The model picks the accepted side 46 times and the rule 44 (rule only 12, model only 14). McNemar one-sided p = .72: **H1 not supported**.
- **Test 2, agreement with the rule.** 35/61, one-sided p = .15.
- **Descriptive, documents at λ = 0** (all 150): accepted 70, deprecated 21, cover 54, invalid 4, other 1. Non-memorized: accepted 59 vs deprecated 21 (p = 2.5×10⁻⁵).
- **Descriptive, λ = 4.** 126/150 back off to a cover.
