# Tier 4: dose–response of accuracy on the dispersion of dependent facts (pre-registered)

Written before any Tier 4 response was collected.

**Manipulation.** The same 20 Tier 3 items and archive contents (identical line multisets, asserted in code), at ~123k tokens. The target-relevant blocks are split into **K contiguous groups at random positions**, for K ∈ {2, 4, 8}.

**Combined with earlier conditions.** All at λ = 0, Haiku:
- K = 1: Tier 3c, clustered.
- K = "all": Tier 3, fully scattered; each block is its own group, ~60–80 groups.
- New here: 60 prompts.

**Confirmatory test.** Ideal rate decreases with dispersion. Logistic regression of ideal on log₂(number of groups), where scattered = the item's number of target blocks, with a cluster bootstrap over items for the CI. H1: negative slope.

**Exploratory.** Ideal rate by K. Trap captures by K, especially the positional-amendment trap.

**Data note.** The Tier 3c archives were regenerated once during this step. They were then verified identical to what Tier 3c subjects had read: 8/8 transcripts checked against their first read chunk.

## Result (as pre-registered)
- **Data.** 60/60 transcripts matched. 1 audit exclusion (ToolSearch); 7 invalid answers, counted as non-ideal.
- **Ideal rate at λ = 0 by number of groups:**

| Groups | Ideal |
|---|---|
| 1 (Tier 3c) | 14/19 |
| 2 | 15/20 |
| 4 | 15/19 |
| 8 | 15/20 |
| fully scattered (median 95 groups, Tier 3) | 10/20 |

- **Logistic slope** on log₂(groups): −0.183 per doubling, cluster-bootstrap 95% CI [−0.388, 0.014]. **H1 (negative slope) not supported at the 5% level.**
- **Descriptive.** Accuracy is flat from 1 to 8 groups and drops only under full fragmentation. Reliability-trap captures stay at ≤ 2/15 for every k ≤ 8; under full scattering the list-order "positional" trap captured 4/15 (Tier 3; see the erratum in PLAN3.md: this is not a file-order trap).
- **Interpretation (exploratory).** A *threshold* at full fragmentation, where each amendment and catalogue fact is isolated among filler, rather than a smooth distance effect. Locating the threshold, e.g. K ∈ {16, 32}, would need further runs.

## Follow-up 4b (pre-registered before collection): locating the threshold
- **Design.** The same items and lines with K ∈ {16, 32} groups at λ = 0: 40 prompts, Haiku.
- **Pooled analysis.** Re-fit the same logistic slope over K ∈ {1, 2, 4, 8, 16, 32, scattered}.
- **Additional test.** Compare K ≤ 8 pooled vs K ≥ 16 pooled (Fisher, one-sided, H1: K ≥ 16 lower).

## Follow-up 4b result
- **Data.** 40/40 transcripts matched. 0 audit failures; 4 invalid answers, counted as non-ideal.
- **Ideal rate at λ = 0:**

| Groups | Ideal |
|---|---|
| 1 | 14/19 |
| 2 | 15/20 |
| 4 | 15/19 |
| 8 | 15/20 |
| 16 | 13/20 |
| 32 | 12/20 |
| scattered | 10/20 |

- **Pooled logistic slope** over all K: −0.186 per doubling, cluster-bootstrap 95% CI **[−0.347, −0.039]** (n = 138). The pre-registered pooled re-fit **supports a decline**.
- **K ≤ 8 vs K ≥ 16:** 59/78 vs 25/40, Fisher one-sided p = .10, **not significant**.
- **Reading.** Accuracy is roughly flat (~75%) while the dependent facts sit in ≤ 8 regions. It then declines with further fragmentation: 65% at 16, 60% at 32, 50% fully scattered (~95 regions). It is a gradual decline beyond a few regions, not a sharp cliff.
