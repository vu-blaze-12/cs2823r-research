# Pilot 17: is Opus's underconfidence in its decisions or only in its words? (pre-registered)

Written 2026-11-25, before any Pilot 17 response was collected.

**Why.** In Pilot 16, Opus's *stated* probabilities that editors kept each value were compressed against the editors' recorded decisions (slope 2.97), with exact gold. The paper's target, granular answering, is a *decision*, and its measurement tool is beliefs revealed by decisions. This pilot elicits Opus's beliefs about the same target with binary menus. It asks whether the compression is also in what Opus *does*, or only in what it *says* (a verbal hedging style).

**Items** (`make_prompts.py`, seed 20261127).
- A seeded random 60 of the 135 Pilot 16 persons, with Pilot 16's documents and editor question. Both claims.
- 5 binary menus per claim: {Y, ABSTAIN} at t ∈ {0.1, 0.3, 0.5, 0.7, 0.9}, λ = t/(1−t). Y earns 1.00 if the editors kept Y and loses λ otherwise.
- 600 prompts, shuffled.

**Subject.** Opus 5.5, 1 sample, audited relay channel. Strict `ANSWER:` parse. An answer other than Y or ABSTAIN makes that claim's revealed belief missing. Duplicates: keep the earliest completed transcript.

**Estimators.**
- Revealed belief per claim: the midpoint of the threshold interval implied by the number of Y answers k, as in Pilot 11 (0.05, 0.2, 0.4, 0.6, 0.8, 0.95).
- Per person: the renormalised q = rev(acc) / (rev(acc) + rev(dep)), clipped to [0.02, 0.98].
- Symmetric slope without intercept, as in Pilots 15 and 16.

**Confirmatory tests** (2; Holm within this study):
1. **Revealed compression.** The revealed slope against the editors' decision exceeds what a calibrated decision-maker would show through the same 5-threshold grid. Null by simulation:
   - beliefs = Opus's own Pilot 16 stated beliefs (renormalised) for these persons;
   - decisions ~ Bernoulli(belief);
   - revealed = renormalised grid midpoints;
   - 4000 draws; one-sided p = share of null slopes ≥ observed.
   - The grid attenuates slopes slightly: on simulated data the null median was ≈ 0.9.
2. **Said vs done** (the Pilot 11 design). For each claim, compare the revealed threshold bin with the bin of the Pilot 16 stated probability. Sign test on discordant claims (revealed above vs below), two-sided.

**Context, not a test.** On these 60 persons, Opus's Pilot 16 *stated* slope is 2.12. This was computed from already-collected verbal data before any menu response.

**Interpretation, fixed in advance.**
- Test 1 significant: Opus's underconfidence about the editors' decision is in its decisions too, so it would affect granular answers.
- Not significant, with the revealed slope near the null: the compression is mainly in stated probabilities.
- Test 2 locates any gap between words and decisions.

`analyze.py` was written before data and dry-run only on simulated responses.

**Interruption (recorded before any analysis).** The account hit its 5-hour usage limit (reset 05:50 ET, 2026-11-25) with 135/600 transcripts completed. Prompts without a completed transcript were re-queued (`todo_resume_*.json`), following the Pilot 9/11 precedent. Duplicates are resolved by the earliest completed transcript.

## Results (analysis run once, 2026-11-25, after collection was complete)
- Coverage: 600/600, 0 duplicates, 0 audit failures, 0 parse failures. 120/120 claims complete; 0 non-monotone λ-sweeps.
- **Test 1 (revealed compression):** slope 1.77 [1.14, 3.57] against the editors' decision. The grid-calibrated null has median 0.91. One-sided p = .017. **Supported.**
- **Test 2 (said vs done):**
  - 75/120 claims fall in the same threshold bin as the stated probability.
  - Revealed above: 20; below: 25; p = .55. No gap between words and decisions.
- **Holm over the 2 tests:** test 1 survives (adjusted .034).
- Context: the stated slope on the same 60 persons is 2.12.

**Interpretation, using the rule fixed in advance.** Opus's underconfidence about the editors' decision is in its *decisions*, not only in its words. Its bet-or-abstain choices are as compressed as its stated probabilities, and the two agree bin for bin. So the compression would carry over to granular answering.
