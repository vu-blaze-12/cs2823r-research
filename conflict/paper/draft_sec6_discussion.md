# §6 Discussion and limitations (draft)

## 6.1 What the results say
**Where conflict handling is hard today: not aggregation, but assumptions and gathering.**
- When the generative process is stated, frontier models compute the exact posterior and act on it. Probabilities elicited from decisions match the true posterior.
- The remaining errors fall in three places:
  - **Assumptions about unstated sources.** Credibility is coherent but compressed, copies are ignored, and independent corroboration is discounted.
  - **Calibration on real conflicts.** Models are underconfident relative to editorial adjudication. This does not shrink with scale, and it does not shrink when decisive provenance statistics are supplied, even though both improve ranking. Yet with the same statistics in a stated synthetic process, the models are exact (Pilot 13). The compression is therefore specific to real-world provenance or to the proxy. Neither real source names nor an unstated process produces it (Pilot 14); an unstated process instead induces a closed-world default, the opposite bias.
  - **Evidence gathering in long contexts** for smaller models: dispersed dependent facts.

**Decisions measure beliefs.**
- With the process stated, binary-menu decisions reproduce the exact posterior. Noise large enough to fake compression is ruled out by the models' own consistency. So revealed-belief tools can be applied where no gold exists.
- Their identification limits still bind. Compressed decisions cannot distinguish "the model trusts the registry less" from "the model holds tempered beliefs" (Proposition 7a). Only a stated-reliability anchor or a human comparison breaks that tie.

**Consistency checks must be derived, not assumed.** The ideal reasoner violates "answers coarsen as λ grows" and "the decade answer contains the year answer". Benchmarks that enforce them penalise correct behaviour. The valid replacements are no strict refinement and restriction, and both follow from the same linearity.

**Long context: identical content, different placement.**
- Identical line multisets make dispersion a controlled variable rather than a by-product of length or of what the context contains.
- With them, three failure profiles appear on the same items:
  - gathering (Haiku);
  - rule application at any length (Sonnet);
  - neither (Opus).
- A benchmark reporting only long-context accuracy would conflate the first two.

## 6.2 Limitations
- **Models.** One family (Claude 5.5), run through an audited agent channel rather than a raw API. Cross-family claims need API runs with ≥ 5 samples; these were not run, pending cost approval.
- **Samples.** 1 sample per prompt, with n = 20–40 items per cell in the long-context tiers. Several secondary contrasts are reported with CIs rather than tests. The model × arrangement interaction in dispersion cost is not significant.
- **Proxy gold on real conflicts.** "Underconfident" means relative to Wikidata editors, who may use evidence beyond the documents shown. Whether editors are right is not established.
- **Synthetic worlds.** Fictional people and stated processes give exact gold, at the price of realism. The natural-conflict arm uses real sources but only birth years.
- **No human anchor.** The revealed credibility scale has not yet been compared with human judgments (planned survey).
- **Benchmark saturation.** Opus solves the hardest long-context tier. Staying informative at the frontier needs harder tiers, which the generators support through depth, entry count and length.

## 6.3 Research hygiene, reported
Every experiment was pre-registered. The following were all caught and reported:
- **Failed replications:**
  - the margin effect;
  - "chance once memory is removed".
- **Errata:**
  - a mislabelled trap (list order ≠ file order);
  - a Bradley–Terry winner definition;
  - a hardcoded λ set.
- **Deviations:**
  - a misrouted relay prompt, caught by byte-identity audit;
  - usage-limit interruptions.
