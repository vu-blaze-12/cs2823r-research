# Tier 2: multi-hop long-context conflicts, Haiku (pre-registered)

Written before any Tier 2 response was collected. This tier was designed *after* seeing Tier 1 results (Haiku: 35/39 ideal in the long condition, no long-context cost), to be much harder.

## Items (`gen_long2.py`, seed 20261124; 20 accepted out of 774 candidates)
**Target evidence:** 8–12 target entries. Their reliabilities appear **only** in a SOURCE CATALOGUE block, with scattered amendments that override it.

**Name linking.** The target may appear under a married name and/or a Latin form. These are linked only by a "Register of names" entry.

**Traps.** Each is verified to flip the λ = 0 ideal answer; every item contains ≥ 3.

| Trap | Items |
|---|---|
| (a) stale (pre-amendment) reliability used | 18 |
| (b) alias entries missed | 15 |
| (c) decoy counted (shares a name with the target, different trade and town, reliability 0.9) | 20 |
| (d) reprint chain counted | 8 |
| (e) voided (retracted) correction honoured | 6 |

**Archive.** Long: ~560 filler people, mean 3,571 lines, ~83k tokens. Short: the target-relevant lines plus the full catalogue, ~73 lines.

**Gold.** The exact posterior under the stated rules (`pilot3/gen.py`).

## Design
20 items × {long, short} × λ ∈ {0, 4} = 80 prompts, Haiku, 1 sample. The channel and audit are identical to Tier 1: Read of the named file only, full coverage required.

## Confirmatory analyses
1. **Long-context cost.** Ideal rate, long vs short, paired. Exact McNemar test, H1: long < short.
2. **Tier difficulty.** Ideal rate in Tier 2 long vs Tier 1 long. Fisher exact test, H1: Tier 2 < Tier 1.
3. **Trap capture** at λ = 0, per trap type and condition. Capture means the answer equals the trap's ideal answer, counted only where that differs from the true ideal.

Exploratory: coverage vs errors; which hop fails, from the reasoning traces (read after scoring).
