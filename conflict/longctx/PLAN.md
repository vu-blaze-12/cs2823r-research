# Long-context adversarial conflicts: Haiku (pre-registered)

Written before any response was collected.

## Question
Short templated conflicts are saturated at the frontier (Pilots 3, 5, 6). Do much harder long-context archives break the models?
- ~51k tokens per archive.
- Adversarial traps.

## Items (`gen_long.py`, seed 20261123; 20 items accepted out of 595 candidates)
**Target evidence:**
- 5–8 scattered sources about the target, stated reliability 0.3–0.9, each stating a year or a decade.
- 1–2 correction notices that refer to target entries **by catalog number only**.

**Traps.** Each item contains all three, and each was verified to flip the λ = 0 ideal answer if mishandled:
1. **Corrections ignored.**
2. **Declared reprints** (2–3) of the least reliable target source counted as independent.
3. **Two namesakes** (same name, different trade *and* town, reliability 0.9) counted as the target. Their years are chosen to flip the answer.

**Archive.** About 290 filler people, each with 3–7 birth entries (including near-miss years), plus their own corrections, reprints and death entries. The target also has irrelevant marriage and deed entries. All lines are shuffled.

**Gold.** The exact posterior from the target's original sources and corrections (`pilot3/gen.py`, brute-force verified), under the stated rules and scoring.

## Conditions
- **long:** the full archive (mean 1,933 lines, ~51k tokens).
- **short:** only the 14 target-relevant lines (the same lines, catalog numbers and traps). This isolates the long-context cost.
- λ ∈ {0, 4}: 20 items × 2 × 2 = **80 prompts, Haiku, 1 sample.**

## Channel
- The subject receives a short prompt naming the archive file and must read it with the Read tool in ≤ 400-line chunks.
- **Audit:**
  - the first turn equals the prompt byte for byte;
  - the only tool calls are Reads of the named file (plus the hand-back);
  - the union of the chunks read covers every line.
- The response is the hand-back, parsed strictly.

## Confirmatory analyses
1. **Long-context cost.** Ideal rate, long vs short, paired by (item, λ). Exact McNemar test, H1: long < short.
2. **Trap capture**, in the long condition at λ = 0: the share of answers equal to the namesake-counting, reprint-counting or correction-ignoring ideal, when that answer differs from the true ideal.
3. **Regret and four-way relation** by condition.
Exploratory: incomplete reads, and their association with errors.
