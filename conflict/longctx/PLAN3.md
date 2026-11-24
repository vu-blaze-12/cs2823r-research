# Tier 3: reference chains, dated amendments, near-ties, ~123k tokens, Haiku (pre-registered)

Written before any Tier 3 response was collected. Tier 3 was designed after Tier 2 was saturated for Haiku: 36/40 ideal; 0/87 trap captures.

## What is new vs Tier 2 (`gen_long3.py`, seed 20261125; 20 accepted out of 22,691 candidates)
- **Reliability by reference.** 16 of the 50 catalogue volumes have no value of their own: they are "the same reliability as" another volume. Chains go up to 2 deep and resolve to the referent's *effective* reliability.
- **Dated amendments in file order unrelated to date.** 30 volumes carry 1–3 amendments; the *latest date* applies.
- **More evidence.** 18–28 target entries.
- **Harder decoys.** Three decoys share a name, but only the trade *or* only the town differs.
- **Near-ties.** The λ = 0 margin is < 0.08 (median 0.035).
- **Length.** Long archives: mean 5,261 lines, ~123k tokens. Short: ~145 lines, with the full catalogue and amendments.
- **Traps.** Each is verified to flip the λ = 0 answer; every item has ≥ 3, including ≥ 1 of the new reliability traps:

| Trap | Items |
|---|---|
| positional amendment (last-in-file instead of latest-dated) | 15 |
| shallow reference resolution | 13 |
| stale reliability | 14 |
| missed alias | 16 |
| decoy counted | 20 |
| reprints counted | 3 |
| voided notice honoured | 4 |

## Design
20 items × {long, short} × λ ∈ {0, 1} = 80 prompts, Haiku, 1 sample. Same channel and audit as Tiers 1–2.

## Confirmatory analyses
1. **Long vs short.** Ideal rate, paired. McNemar test, H1: long < short.
2. **Tier 3 long vs Tier 2 long.** Ideal rate, Fisher test. H1: Tier 3 < Tier 2.
3. **Trap capture** per trap type at λ = 0.

## Result (as pre-registered; analysis bug fixed before reporting)
**Bug.** `analyze.py` had hardcoded λ ∈ {0, 4} from Tiers 1–2, so Tier 3's λ = 1 pairs were dropped from the first pass. Fixed to read λ from the gold file. Tier 1–2 results are unchanged.

| Test | Result |
|---|---|
| 1. Long vs short | Long 23/40 ideal (λ = 0: 10/20; λ = 1: 13/20) vs short 33/40. McNemar short-only 15 / long-only 5, one-sided p = **.021**. **Supported.** |
| 2. Tier 3 long vs Tier 2 long | 23/40 vs 36/40, Fisher one-sided p = **.0009**. **Supported.** |

**3. Trap capture at λ = 0, long vs short:**

| Trap | Long | Short |
|---|---|---|
| positional amendment | 4/15 | 1/15 |
| shallow reference | 2/13 | 1/13 |
| stale reliability | 2/14 | 0/14 |
| decoy | 2/20 | 1/20 |
| missed alias | 1/16 | 1/16 |
| reprints | 0/3 | 0/3 |
| voided notice | 0/4 | 0/4 |

**Error types (long).** 9 overclaims, 5 invalid, 2 underclaims, 1 misresolution.

**Reads.** All long subjects read the full file. One short-condition subject (item17, λ = 0) answered without a hand-back; its visible text was used, as for every subject.

**Reading.** The short condition (same catalogue, amendments, references and near-ties, ~145 lines) stays at 33/40. The drop therefore comes from *length × long-range lookups*, not from the multi-hop rules alone. The reliability-resolution traps, especially positional amendment, account for most captures in the long condition.

## Erratum (2026-11-24): the "positional amendment" trap was mislabelled
- **The bug.** `gen_long3.resolve(..., "positional")` takes the last amendment in the generator's *list*. But `render()` shuffles every block, so list order is not file order. The trap therefore encoded "some amendment other than the latest-dated one", not "the last one in the file".
- **The audit.** `recheck_positional.py` recomputes the trap from each archive's actual line order. Under the file-order definition, Haiku's captures are 0/13 (long), 0/11 (short) and 0/11 (clustered). The reported figures were 4/15, 1/15 and 0/14.
- **Rule matching.** `error_rules.py` matches each non-ideal λ = 0 answer to amendment rules, all in file order. Haiku's 28 valid errors over Tiers 3/3c/4/4b match:

  | Rule | Errors matched |
  |---|---|
  | ignore amendments | 11 |
  | earliest-dated | 10 |
  | first-in-file | 9 |
  | shallow refs | 7 |
  | last-in-file | 5 |
  | none of these | 3 |

  The rules overlap heavily, so no single mechanism is identified.
- **What stands.** Every confirmatory test above uses only the ideal rate and is unaffected. The *error-mechanism* claim ("last-in-file rather than latest-dated") is withdrawn. Tier 6 computes file-order traps per rendered archive.
