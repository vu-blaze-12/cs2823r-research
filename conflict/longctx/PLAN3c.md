# Tier 3-clustered: is the Tier 3 drop about length or about lookup distance? (pre-registered)

Written before any Tier 3c response was collected.

**Manipulation.** The same 20 Tier 3 items and archives, with the identical multiset of lines (verified). The only change: all target-relevant blocks are kept contiguous at a random position, with the filler shuffled around them. Target-relevant blocks are:
- target entries, notices, retraction, reprints and register entries;
- decoys;
- the SOURCE CATALOGUE and every dated amendment;
- the irrelevant target fact.

The archives are still ~123k tokens. λ ∈ {0, 1}: 40 prompts, Haiku, 1 sample, same channel and audit.

**Confirmatory test.** Ideal rate, clustered vs scattered (Tier 3 long), paired by (item, λ). Exact McNemar test, two-sided.
- If clustered > scattered, the drop is driven by **lookup distance**.
- If there is no difference, the drop is driven by **total length**.

**Exploratory.** Trap captures by type in the clustered condition.

## Result (as pre-registered)
- **Data.** 39/40 transcripts matched their prompt byte for byte. The missing one is excluded, so there are 39 pairs.
- **Clustered vs scattered:** 31/39 vs 22/39 ideal. Clustered-only 12, scattered-only 3; McNemar two-sided p = **.035**.
- **Trap captures at λ = 0, clustered vs scattered:**

| Trap | Clustered | Scattered |
|---|---|---|
| positional amendment (mislabelled; see the PLAN3 erratum) | 0/14 | 4/15 |
| stale | 2/13 | 2/14 |
| shallow | 1/13 | 2/13 |
| decoy | 2/19 | 2/20 |
| alias | 1/15 | 1/16 |

- **Conclusion.** With total length (~123k tokens) and content held fixed, gathering the dependent facts in one place restores accuracy to the short-archive level (33/40). The Tier 3 failure is driven by the **distance between facts that must be combined**, not by length per se.
