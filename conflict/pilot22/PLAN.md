# Pilot 22: is aggregation still solved when corrections, namesakes and reliabilities are pivotal? (pre-registered)

Written 2026-11-25, before any Pilot 22 response. Prompted by a mock review (W3).
- "Aggregation is solved" (Pilots 1, 3, 5) rests on items where namesakes never changed the ideal answer and ignoring corrections mattered on only 7/72.
- This pilot builds items where each feature is **pivotal by construction**, and adds a no-reasoning condition.

**Items** (`make_prompts.py`, seed 20261202).
- Pilot 3's generator, stated rules and rendering; 5–8 sources; items with max posterior > 0.9 dropped.
- 60 items in three strata of 20, by rejection sampling at λ = 1:
  - **corrections:** ignoring the correction changes the ideal answer;
  - **namesakes:** counting the namesake document (made plausible: within one year of a claim) as a reliable source changes it;
  - **reliability:** both the majority-year and equal-reliability policies are non-ideal.
- λ ∈ {0, 1, 4}: 180 prompts per condition.
- Heuristic ideal rates on these prompts: ignore-corrections 146/180, count-namesake 128, equal-reliability 120, λ-blind MAP 108, top source 77, majority year 35.

**Conditions.**
- **think:** Pilot 3's format ("Think as much as you need"), for Haiku, Sonnet and Opus.
- **fast:** "Answer immediately, without any reasoning", for Sonnet only.
- 1 sample, audited relay channel, strict parse; invalid answers count as non-ideal.

**Confirmatory tests** (4; Holm within this study):
1–3. **T1 (per model, think):** the model's ideal answers exceed those of the best heuristic, chosen on these prompts (ignore-corrections). Exact McNemar, one-sided.
4. **T2:** Sonnet think > Sonnet fast. Exact McNemar, one-sided.

Ideal rates per stratum and per model are reported descriptively.

**Interpretation, fixed in advance.**
- T1 supported with ideal rates of at least about 90%: "aggregation is not the bottleneck" holds on items that exercise every feature.
- Ideal rates well below Pilot 3's: aggregation is *not* solved once features are pivotal, and the paper's claim is narrowed accordingly.
- T2 measures how much of the success depends on explicit reasoning.

**Deviation (recorded before any analysis).**
- 30/180 Opus transcripts called the Bash tool (18 correction items, 12 reliability items), apparently to compute the posterior with code. The audit excludes them.
- `analyze.py`, written before data, scores an excluded prompt as non-ideal. That remains the primary analysis; it is conservative for Opus.
- **Added now, before analysis:** a sensitivity analysis that drops audit-failed prompts from that model's comparisons (paired comparisons use only prompts both sides answered validly).
- Tool use on a "think as much as you need" prompt is itself reported as a finding.

## Results (analysis run once, after collection was complete)
- **Coverage.**
  - Haiku: 180/180; 3 audit failures, 13 invalid answers.
  - Sonnet: 360/360 (1 mis-copied prompt re-run); 0 audit failures; 6 invalid (think).
  - Opus: 180/180; 30 audit failures (Bash), 0 invalid.
- Best heuristic: ignore-corrections, 146/180.

| | Ideal (primary: audit failures count as non-ideal) | T1 vs best heuristic | By stratum: corrections / namesakes / reliability | Sensitivity (valid answers only) |
|---|---|---|---|---|
| Haiku | 153/180 (85%) | 26 vs 19, p = .19 | 47 / 50 / 56 of 60 | 153/177; 26 vs 17, p = .11 |
| **Sonnet** | **170/180 (94%)** | **34 vs 10, p = .0002** | **60 / 56 / 54** | same |
| Opus | 149/180 (83%) | 25 vs 22, p = .39 | 42 / 59 / 48 | **149/150 (99%)**; 25 vs 1, p = 4e-7 |
| Sonnet fast (no reasoning) | 161/180 (89%) | — | — | — |

- **T2:** Sonnet think beats fast, 15 vs 6, p = .039.
- **Holm over the 4 tests:** only Sonnet's T1 survives (adjusted .0008). T2 is adjusted to .12.

**Interpretation, using the rules fixed in advance.**
- **For Sonnet, "aggregation is not the bottleneck" holds on items that exercise every feature:** 94% ideal, and every correction-pivotal item right.
- **Opus** is ideal on 149/150 of its tool-free answers. In 17% of transcripts it wrote code to compute the posterior. The primary test (tool use scored as failure) is therefore not supported; the pre-specified sensitivity analysis strongly is.
- **Haiku** is not better than the best heuristic and is weakest on correction-pivotal items (47/60). Aggregation *is* a bottleneck at small scale.
- **Without reasoning,** Sonnet still reaches 89%. Reasoning helps modestly (not significant after Holm).
