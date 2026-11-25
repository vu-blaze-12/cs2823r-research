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
