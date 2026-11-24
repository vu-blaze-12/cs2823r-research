# Long-context conflict benchmark

This benchmark tests long-context evidence aggregation with exact gold. Fictional archives of reference entries contain one target person's conflicting birth-year evidence, scattered among hundreds of other people. The stated rules define a unique Bayes-optimal answer under the stated scoring rule (`../pilot3/gen.py`, brute-force verified). Each item carries traps that are verified to flip the answer if mishandled.

## Tiers (all generated deterministically from seeds)

| Tier | Size | What must be combined | Generator / prompts |
|---|---|---|---|
| 1 | ~51k tokens | target entries; corrections by catalog id; reprints; namesakes | `gen_long.py`, `make_prompts.py` |
| 2 | ~83k | + reliability only via a catalogue with amendments; aliases via a name register; alias decoys; reprint chains; retractions | `gen_long2.py`, `make_prompts2.py` |
| 3 | ~123k | + "same reliability as" chains (depth ≤ 2); dated amendments out of order; 18–28 entries; one-attribute decoys; near-ties | `gen_long3.py`, `make_prompts3.py` |
| 3c / 4 | ~123k, identical lines | Tier 3, with the dependent facts in K contiguous regions (3c: K = 1; 4: K = 2…32) | `make_prompts3c.py`, `make_prompts4*.py` |
| 6 | ~123k, identical lines across scattered / clustered | reference chains to depth 4; amendments *withdrawn* by id-citing entries; no near-ties (margin ≥ 0.08); traps computed from file order | `gen_long6.py`, `make_prompts6.py` |

Every tier also has a **short** condition: only the target-relevant lines, plus the catalogue for Tiers 2–3.

## Difficulty knobs
- archive length (`n_people`);
- number of target entries;
- trap types (all verified to flip the answer);
- reliability indirection (catalogue, amendments, reference chains);
- name linking (aliases, decoys);
- near-tie margin;
- **dispersion K** of the dependent facts.

## Protocol
- The subject reads the archive file in 400-line chunks with the Read tool. This keeps the prompt short, so it can be relayed byte for byte.
- `collect.py` audits:
  - the first turn is byte-identical to the prompt;
  - the only tool calls are Reads of the named file;
  - the reads cover every line.
- `analyze.py <model> <tier>` scores the ideal rate, regret, four-way relation and trap capture.
- `compare3c.py` and `dose.py` run the length-vs-distance comparison and the dose–response.

## Results (Haiku 5.5; pre-registered in `PLAN*.md`)

| Tier / condition | Ideal |
|---|---|
| Tier 1 long / short | 35/39 vs 30/39 |
| Tier 2 long / short | 36/40 vs 33/39 (0/87 trap captures) |
| Tier 3 long / short | **23/40 vs 33/40**, p = .021 |

**Tier 3, same archive, dependent facts:**

| Arrangement | Ideal |
|---|---|
| clustered (K = 1) | 31/39 |
| scattered | 22/39 |

p = .035.

**Dose–response over K (λ = 0):**

| K | 1–8 | 16 | 32 | ~95 |
|---|---|---|---|---|
| Ideal | ~75% | 65% | 60% | 50% |

Slope CI excludes 0.

**Takeaway.** Neither length nor multi-hop rules alone hurt Haiku. *Combining many dependent facts that are fragmented across a long context* does. *Erratum:* an earlier version said the characteristic error was applying the last-in-file amendment. That trap was computed from the generator's list order, not the file order (see PLAN3.md). Under the actual file order it captured 0/13. The errors are consistent with several amendment mis-resolutions, most often ignoring amendments, and the design does not separate them.

## Scale: Sonnet 5.5 (Tier 5, `PLAN5.md`)
Same prompts as Tier 3 / 3c.

| Condition | Sonnet | Haiku |
|---|---|---|
| short | 31/40 | 33/40 |
| long, scattered | 34/40 | 23/40 |
| long, clustered | 38/40 | 31/39 |

- No long-context cost for Sonnet (p = .91). Clustering helps only directionally (p = .11). Sonnet beats Haiku on the long archives (p = .006).
- **Tier 6** (`PLAN6.md`) deepens the dependencies to test whether the distance effect reappears at Sonnet's scale.
