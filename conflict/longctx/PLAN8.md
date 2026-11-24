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
