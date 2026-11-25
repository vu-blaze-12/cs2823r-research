# Tier 8: confirmatory replication of Haiku's dispersion effect (pre-registered)

Written 2026-11-24, before any Tier 8 response. Replication start time (UTC): **2026-11-24T18:46:27Z**. Only transcripts that start after this time are used.

**Why.** Haiku's dispersion effect rests on Tier 3 long < short (p = .021) and Tier 3c scattered < clustered (p = .035). Both survive Holm only within their own study (paper, Table E). The Tier 6 Haiku result points the same way (p = .14). The headline long-context claim needs a clean confirmation.

**Design.**
- Haiku 5.5.
- The **byte-identical** Tier 3 long (scattered) and Tier 3c (clustered) prompts, 20 items × λ ∈ {0, 1}, **2 fresh samples each**: 160 long reads (`todo8_haiku.json`).
- Same audited channel and audit.
- Invalid answers count as non-ideal.

**Single confirmatory test.** No multiplicity correction is needed.
- The unit is (item, λ): 40 units.
- d = (# ideal among the 2 clustered samples) − (# ideal among the 2 scattered samples).
- One-sided sign test on the units with d ≠ 0. H1: d > 0 (clustered better).
- If a unit has fewer than 2 valid transcripts in either arm, use the available ones, scaled to the share of ideal answers. Units with no transcript in an arm are dropped.

**Power** (simulation, independent Bernoulli outcomes): 0.87 at the original effect (56% → 79%), 0.53 at half that effect (+15 pp). The original estimate is probably inflated (winner's curse), so a null here is informative but not conclusive.

**Interpretation, fixed in advance.**
- p < .05: the dispersion effect is confirmed for Haiku.
- p ≥ .05: the paper reports the long-context dispersion effect as not confirmed, with the replication estimate and CI.

**Exploratory.**
- Ideal rates per arm, with a unit-cluster bootstrap CI on the difference.
- Pooled with the original Tier 3/3c data.

**Timestamp note.**
- This plan and `analyze8.py` were written before launch.
- They were committed to the public repository as `8005be7` at 18:48:44Z, about 2 minutes after the subject launch at 18:46:27Z, and before any Tier 8 response was examined.
- The analysis script was sanity-checked only on pre-T0 (Tier 3/3c) transcripts, through a copy with an earlier cutoff.

**Deviation (recorded during collection, before analysis).**
- The session's permission classifier refused one subject launch, `t3c-item01-long-L0#r1`. It was not retried or worked around, and is recorded as missing.
- Unit (item01, λ = 0) therefore has 1 clustered transcript. The pre-registered missing-data rule applies: the share of ideal answers among available transcripts.
- Any further refusals are handled the same way and listed here.

**Interruption (recorded before any analysis).**
- Both coordinators stopped at the 5-hour usage limit (reset 16:40 ET, 2026-11-24). Collection is incomplete: 101 of 160 transcripts had started at the last count.
- The loop was then cancelled by the user. No Tier 8 result has been examined.
- To resume, re-queue only prompts without a completed post-T0 transcript (keeping the refused entry skipped), then run `analyze8.py <subagents_dir>` once.

**Resumption (2026-11-25 06:0x UTC, before any analysis).**
- A count-only script (reads first turns, models and stop reasons, never answers) found 130 of 159 queued transcripts completed post-T0.
- The 29 prompts without a completed transcript (`todo8b_A.json`, `todo8b_B.json`) were re-launched through two relay coordinators, same channel and audit. The refused entry stays skipped.
- `analyze8.py` will be run once after collection ends.

## Result (analysis run once, 2026-11-25, after collection ended)
- Transcripts: 159 of 160 (1 refused launch). Audit failures 0; invalid answers 11 (counted as non-ideal); 1 partial read. 39 units have 4 transcripts and 1 has 3.
- Ideal: scattered 58/80, clustered 67/79.
- **Confirmatory sign test: clustered better in 17 units, scattered better in 8, 15 ties; one-sided p = .054. By the rule fixed in advance, the dispersion effect is NOT confirmed for Haiku.**
- Exploratory: difference +12.3 pp, unit-cluster bootstrap 95% CI [−1.5, +26.2]. The direction and size are consistent with the original (+22 pp) after the expected shrinkage.
- Exploratory, pooled with the original Tier 3/3c Haiku data (not independent of the discovery, so not a confirmation): scattered 81/120, clustered 98/118; +15.6 pp [+3.9, +27.2]; sign test 19 vs 9, p = .044.
- Files: `raw8_haiku.jsonl` (replication transcripts). The pooled numbers come from the same script with the T0 cutoff removed.
