# §4 Benchmark and measurement protocol (draft)

## 4.1 Item families

| Family | Evidence process | Gold | Purpose |
|---|---|---|---|
| **Stated-process (R1)** | Sources with stated reliabilities and year/decade claims; corrections with stated accuracy; namesakes; declared copies | Exact posterior → S*_λ (checked against brute-force enumeration) | Is aggregation itself Bayes-optimal? |
| **Binary menus (R1)** | Same documents; menu {N, ABSTAIN} at thresholds t, with λ = I(N)·t/(1−t) | Exact p_N; ideal = N iff p_N > t | Are posterior *values* right? Do decisions implement them? |
| **Unstated (R2b)** | Realistic source types or real reference-work names on fictional people; nothing about reliability | None; revealed beliefs via LP / Bradley–Terry | What do models *assume* about sources? |
| **Real conflicts** | Wikidata persons whose birth year has a reasoned deprecated statement (census of 603 candidates) | Proxy: editor-accepted value | Does assumed credibility match editorial practice? |
| **Long context (Tiers 1–6)** | Stated process inside archives of 51k–123k tokens (290–820 filler persons); reliability reached only through a catalogue, reference chains (depth ≤ 4), dated amendments and withdrawals, a name register, retractions and reprint chains | Exact S*_λ. Every trap is verified to flip the answer, and computed from the rendered file's line order | Can models *gather* the evidence they aggregate so well? |

**Long-context knobs.**
- The rendering is held fixed while dependency structure and placement vary:
  - *scattered*: every block at a random position;
  - *clustered*: the same lines, with the target blocks contiguous;
  - *K-region*: the target blocks split into K contiguous groups.
- *short*: only the target-relevant lines plus the full catalogue.
- Scattered and clustered archives contain identical line multisets (asserted in code).
- So any difference between them is attributable to **where** the facts sit, not to what is in the context.

## 4.2 Scoring
- A correct answer earns I(N) = −log₂Q(N)/H(q): 1.00 (year), 0.62 (decade), 0.23 (century). A wrong answer costs λ; ABSTAIN scores 0. The rule is stated verbatim in every prompt.
- **Primary metric:** ideal rate (answer ∈ argmax set).
- **Secondary metrics:** regret, trap capture (answer equals a trap's answer), and error type relative to the ideal node (overclaim, underclaim, misresolution, invalid).

## 4.3 Subject protocol
Subjects are fresh Claude agent instances, launched by relay coordinators that pass the prompt through unchanged. Every transcript is audited:
1. **Byte-identity.** The subject's first turn equals the prompt byte for byte. Matching is by content, so a misrouted launch is detected; this happened once, with 10 prompts re-run.
2. **Model.** The recorded model ID contains the intended model name.
3. **Tools.** None in short conditions. In long conditions, only Read of the named archive file, with line coverage recorded. Any other tool call excludes the transcript.
4. **Parsing.** The final line must match `ANSWER: <node>` or `PROB: <number>` exactly. Unparseable or off-menu answers count as invalid (non-ideal); lenient parses are reported only as sensitivity checks.
5. **Duplicates and interruptions.** The earliest *completed* transcript is kept. Prompts cut off by usage limits are re-queued; completed invalid answers are not.

Why not run subjects through the model API? Claude Code workflow subagents were found to receive a relay of the orchestrating conversation. In a screen of 260 subjects this relay changed results (p = .003 on two outcomes). The audited Agent-tool channel removes it, and byte-identity verifies that it did.

## 4.4 Pre-registration and analysis hygiene
- Each experiment has a `PLAN.md` written before any response was collected. It fixes the items (seeded generators), conditions, tests and interpretation rules.
- Deviations are appended with timestamps and causes: response channel, crash top-ups, rate-limit resumption, a coordinator copy error, and a test amended before data because simulation showed discretisation bias.
- **Analysis code is checked on a simulated ideal responder** before data arrive. This caught a discretisation-biased test (Pilot 11) and an unidentified MLE (Pilot 10).
- **Errata are reported:**
  - a mislabelled trap (Tier 3 "positional amendment": list order ≠ file order);
  - a Bradley–Terry winner definition (Pilot 8);
  - a hardcoded λ set (Tier 3 analysis).
- **Failed replications are reported:** the margin effect (Pilot 6) and "chance once memory is removed" (Pilot 9).

## 4.5 Release
- Generators with seeds.
- Exact oracles (`posterior`, brute-force checkers).
- Rendered archives.
- Prompts with gold kept separate.
- The audit and collection scripts.
- Raw transcripts' parsed fields.
- Every `PLAN.md`.
