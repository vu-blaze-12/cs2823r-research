# Pilot 20: does memory of Wikidata drive Opus's accuracy and compression? (pre-registered)

Written 2026-11-25, before any Pilot 20 response. Prompted by a mock review (W2a).
- The closed-book screen removes only persons whose birth year is recalled exactly.
- Partial or implicit memory of Wikidata could produce accuracy beyond what the documents justify, with confidence anchored to the documents. That would look like underconfidence.

**Persons.** Pilot 19's 131 screened persons. Models: Opus 5.5 and Sonnet 5.5, 1 sample each, audited relay channel.

**Conditions** (`make_prompts.py`). Pilot 19's editor question with one change each:
- **anon:**
  - the person's name is replaced by an invented name, and the description is dropped;
  - any source label containing a token (≥ 3 letters) of the real name becomes "a biographical dictionary";
  - sources and years are otherwise unchanged.
- **swap:** the real name is kept, but each source states the *other* year (accepted ↔ deprecated). The documents now point the other way.
- 131 × 2 claims × 2 conditions × 2 models = 1,048 prompts.
- Baseline: Pilot 19's answers for the same persons and models.

**Confirmatory tests** (Opus; Holm over the 4 tests listed):
1. **H1:** Opus's anon slope > 1 (exact parametric null). Compression survives removing identity.
2. **H2:** Opus's hit rate, original vs anon, on the same persons. Exact McNemar, two-sided. Memory predicts anon < original.
3. **H3 (Opus):** under swap, a document-reader flips its favoured side.
   - Among persons whose favoured side does *not* flip, memory predicts more who still favour the accepted year than who favour the deprecated year in both conditions.
   - One-sided binomial on those two counts.
4. **H3 (Sonnet):** the same test for Sonnet.

Sonnet's H1 and H2 are reported descriptively.

**Interpretation, fixed in advance.**
- H1 supported and H2/H3 not: the compression is not explained by identity-linked memory.
- H2 or H3 supported for Opus: memory contributes to Opus's accuracy. The paper says that its underconfidence relative to editors may partly reflect a refusal to use what it recalls, under a documents-only instruction.

`analyze.py` was written before data and dry-run only on simulated responses.

## Results (analysis run once, after collection was complete)
- Coverage: 524/524 per model. Duplicates resolved by earliest completed transcript: 2 per model. Audit failures: 0. Parse failures: Sonnet 4, Opus 0.

| | Opus | Sonnet (descriptive except H3) |
|---|---|---|
| H1: anon slope | **2.44 [1.77, 3.41]**, p < .001 | 1.98 [1.33, 2.89], p = .002 |
| H2: hit rate, original → anon (discordant) | 80.2% → 78.6% (11 vs 9), p = .82 | 79.0% → 74.8% (11 vs 6), p = .33 |
| H3: swap, flips following documents | 87/127 | 92/123 |
| H3: non-flips favouring accepted vs deprecated | 26 vs 14, p = .040 | 20 vs 11, p = .075 |

- **Holm over the 4 tests** (H1, H2, H3 Opus, H3 Sonnet): only H1 survives (adjusted p ≤ .001). H3 for Opus is adjusted to .12.

**Interpretation, using the rule fixed in advance.**
- H1 is supported and H2/H3 are not. **Identity-linked memory does not explain Opus's compression.**
  - Removing names leaves its accuracy unchanged (80% vs 79%).
  - Removing names does not remove the compression; the slope is 2.44, larger than with names (1.59 in Pilot 19).
  - With the years swapped, both models follow the documents for about 70–75% of persons.
- A weak residual memory trace (26 vs 14 non-flips) is not significant after Holm.
- Exploratory: without names, Sonnet is also significantly compressed (1.98). Real names may make the models hedge *more* toward the documents, or the difference may be sample noise. Not tested.
