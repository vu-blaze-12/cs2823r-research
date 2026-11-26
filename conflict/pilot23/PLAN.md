# Pilot 23: test-retest reliability of Opus's editor-question compression (pre-registered)

Written 2026-11-25, before any Pilot 23 response. Prompted by a second mock review (W2, Q3).
- Opus's editor-question slope was 2.97 in Pilot 16 and 1.59 in Pilot 19 (different persons).
- Each forecast is a single sample, so it is unclear how much of that gap is sampling noise.

**Design.**
- Pilot 19's 131 screened persons and byte-identical editor-question prompts (`pilot19/prompts_editor.json`).
- Opus 5.5, **3 new samples per prompt**: 786 prompts, launched as three replicate passes r1–r3. The prompts are identical across passes; each transcript is matched to a pass by launch order.
- With Pilot 19 itself as r0, there are 4 samples per claim. Same audited channel; tool-using transcripts are excluded.

**Matching rule.** Within each prompt, completed transcripts are ordered by start time and assigned r1, r2, r3 in that order. Extra transcripts are dropped.

**Confirmatory tests** (2; Holm):
1. The slope of the **mean** forecast (renormalised q, averaged in logit space over available replicates r0–r3) is > 1. Exact parametric null, one-sided.
2. Test-retest reliability: the mean pairwise Pearson correlation of logit q across replicates is > 0.5. Bootstrap CI over persons, one-sided against 0.5.

**Reported descriptively.**
- The slope of each replicate separately (r0–r3) and its range: the size of the slope's sampling variability at fixed persons.
- Hit rate and mean confidence for each replicate.

**Interpretation, fixed in advance.**
- If per-replicate slopes on the *same* persons vary as much as 1.6 vs 3.0, the Pilot 16 / 19 gap is plausibly sampling noise.
- If they are tight (e.g. all within ±0.3), the gap reflects person samples or session differences.

**Status (2026-11-25, before any analysis).**
- Collection stopped partway: the 5-hour usage limit hit (reset 20:50 ET) while the first 3 of 18 batches were running, and the user then ended the research loop.
- No Pilot 23 result has been examined.
- To resume: re-queue prompts without enough completed transcripts (assign replicates by start order, as specified), then analyse once.
- **Resumed 2026-11-26 01:10 ET.** 64/786 transcripts were complete. The 722 still needed are re-queued (`todo_r_*.json`). Replicates are still assigned by start order.
- **Analysis script written 2026-11-26, before any Pilot 23 response was examined.** `analyze.py` was dry-run only on simulated forecasts (`analyze.py simulate`: true stretch 1.8, recovered 1.81). It will be run once on real data after collection is complete. Implementation details fixed now:
  - Replicates with an audit or parse failure are excluded, and the mean forecast uses the available replicates.
  - Test 2 bootstraps persons (4,000 draws) and averages the 6 pairwise correlations over persons present in both replicates.
