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
