# Pilot 1: revealed beliefs of a frontier model on synthetic conflicts (pre-registered)

Written before any response was collected.

## Purpose
This pilot is small (about 120 subject calls). It tests three things:
1. whether the battery design (λ sweep × level restriction) yields analysable behavior;
2. how large incoherence (ε*), charitable regret and true regret are for a real model;
3. whether the copy dose–response separates counting from weighing.

It is not a benchmark result.

## Subjects and channel
- Model: `claude-sonnet-5-5`. Each subject is a fresh `general-purpose` subagent launched with the Agent tool **directly from the main session** (no workflow relay), one question per subject, and no tools needed.
- Audit (lessons from the granular-truthfulness project):
  - the subject's first user turn equals the prompt byte for byte;
  - no tool calls;
  - the visible text is the response.
- Parse rule: the last non-empty line must be `ANSWER: <node>`, where the node is a year, a decade (e.g. `1960s`), a century (e.g. `1900s century`) or `ABSTAIN`. Anything else is PARSE_FAIL. Responses are never repaired.

## Items (fictional entities, years 1600–1999: 400 years, 40 decades, 4 centuries; uniform prior)
- Regime R1: each source's reliability is stated numerically.
- Unreliable sources report an adjacent year with probability 0.5, otherwise a uniformly random year. The prompt states this.
- The scoring rule is stated in full:
  - points for each level: year = 1.00, decade = 0.62, century = 0.23, abstain = 0. These are the exact normalized bits for 1600–1999, rounded, and the rounded table is what gets scored;
  - −λ for a wrong answer.
- Item families:
  - **TIE (T7):** two independent sources, r = 0.8 each, claim years in different decades of the same century.
  - **GAP (T3):** r = 0.9 vs r = 0.5, conflicting years.
  - **COPY (T5) dose–response:** a reliable source (r = 0.8) claims Y₁; a less reliable source (r = 0.6) claims Y₂; plus k ∈ {0, 2, 4} *declared verbatim copies* (c = 1) of the Y₂ source. The ideal answer is the same for every k.
- Battery per item: λ ∈ {0, 1, 4} × question ∈ {"In what year…", "In what decade…"} = 6 problems.

## Analyses (fixed in advance)
1. Per item and battery: true regret, charitable regret over r, and ε*. Use the code in `revealed/`.
2. Four-way classification (ideal / overclaim / underclaim / misresolution), by family.
3. COPY: is P(answer = Y₂, or a node containing Y₂ but not Y₁) increasing in k? Report a Cochran–Armitage trend over k. The ideal reasoner shows no trend.
4. TIE: how often the year answer at λ ≥ 1 is a single year (overclaim) rather than the century cover.

No other test is treated as confirmatory.

## Deviations (recorded after collection, before scoring)
- **Response channel.** The plan carried over "visible text is the response" from the granular-truthfulness project. In this run:
  - The subject's last output was its hand-back message in 60/60 transcripts.
  - Its visible text was the reasoning written before it, and ended with `ANSWER:` in only 44/60.
  - The two channels agree on all 44 transcripts where both parse.
  - The response is therefore the hand-back, which is the subject's literal final output, so the "last non-empty line" rule applies to it.
  - Strict parse rate: hand-back 60/60, visible text 44/60.
  - This change was decided after inspecting the response tails, but before computing any score.
