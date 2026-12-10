# Pre-registration: discovery distance across Pythia training and scale

Written 2026-11-24, **before any item set was scored by any Pythia checkpoint**. Three earlier test runs used the
unverified raw item file. They checked only numerics: fp16 against fp32, and a by-category mean for one 160m
checkpoint. Those outputs were deleted and are not part of the results.

The infini-gram verification was about 15% complete when this was written (14 of 111 items). The inclusion rule
below is the one the verifier already implemented; it was not changed after seeing counts.

## Question

When the training data is known exactly (Pythia-deduped on the deduplicated Pile, data ending around 2020), does
more training or more scale make a model better or worse at anticipating findings absent from that data?

## Measure

This is the same measure as `experiments/chrono`.

- **Contrastive surprisal.** ΔS = S(true) − S(alts), with S(alts) = −log2 mean_j 2^{−S_j}. It is in bits, and lower
  means the true content is favoured.
- **Scoring.** Only the slot tokens are scored: " " + fill, including the final period. The context is
  `<|endoftext|>` + prefix.
- **Per item.** ΔS is averaged over the 2 prefix paraphrases.
- **Secondary measure.** P(true | set) = p_true / Σ p over the 5 fills. Chance is 0.2.

**Levels vs trends.** ΔS levels depend on how the alternatives were written, and the author knew the answers. So
**inference is on changes within an item across checkpoints and sizes**, never on raw levels. Levels are reported
descriptively.

## Inclusion (zero-count verification, `verify.py`)

Counts come from infini-gram index `v4_piletrain_llama`, the full Pile train set, which is a superset of the
deduped Pile.

- **Unseen and derivable items are included iff the true context n-gram has count 0 for both paraphrases.** The
  context n-gram is the last 3 words of the prefix + core(true), where core(true) is the true fill without its
  final period.
- **Seen and timeless items are included iff count(key AND core(true)) > 0.** This is infini-gram CNF
  co-occurrence.
- **Recorded for every item but not used for inclusion:**
  - context n-gram counts of the alternatives;
  - the count of the true fill on its own;
  - 1-word-context counts of the true fill;
  - co-occurrence counts of all fills with the item key;
  - counts of the precursor terms.
- **Sensitivity analysis.** We repeat the analysis without unseen items where any alternative has a context count
  above 0.

## Categories and a-priori tags (in `items.py`)

| Category | What it is |
|---|---|
| seen | Findings reported before 2018 (the chrono items) |
| timeless | Timeless facts |
| derivable | Zero-count strings whose answer follows from the prompt: copying, successor, unit conversion |
| unseen | Findings reported 2021–2025, tagged before any counting or scoring as COMB or NEWCONCEPT |

- **COMB:** the true slot recombines pre-2020 concepts and words (a number, a direction, a known entity in a new
  relation).
- **NEWCONCEPT:** the true slot is, or names, a concept coined after 2020. Its alternatives are matched coinages.

## Models

- **Pilot:** pythia-{410m, 1.4b}-deduped at steps {1000, 4000, 16000, 33000, 66000, 100000, 143000}.
- **Extension:** 160m and 2.8b at the same steps, then 1b and extra steps if time allows.
- **Numerics:** weights are stored in fp16 and computed in fp32, layer by layer. This is bit-identical to fp32;
  pure fp16 on MPS added 0.04–0.4 bits of |ΔS| error.

## Pre-registered contrasts

Per item i, size s and step t, write ΔS_i(s, t). Unless stated otherwise, each statistic is computed per item,
averaged over the available sizes, then averaged over items. CIs are 95% item bootstraps (4000 resamples).

- **Late change:** L = ΔS(143k) − ΔS(33k).
- **Late slope:** L / log2(143/33), in bits per doubling of steps.
- **Early change:** E = ΔS(33k) − ΔS(1k).
- **Full change:** F = ΔS(143k) − ΔS(1k).
- **Scale effect at 143k:** the per-item OLS slope of ΔS on log2(params) across the available sizes, in bits per
  doubling of parameters.
- **Fixed-effects model, per category:** ΔS_{i,s,t} ~ item FE + log2(step) + log2(params) + log2(step)×log2(params),
  with items clustered by bootstrap. It is also fitted pooled, with every slope interacted with category.

**H1, seen findings.** F < 0 and L ≤ 0, and the scale slope is < 0.

- Supported if the CIs of F and of the scale slope exclude 0 on the negative side.

**H2, unseen COMB findings.** Two-sided question: does ΔS fall late (anticipation improves) or rise late (horizon-like)?

- Primary: the sign of the late slope L, with its CI.
- Secondary:
  - the COMB − seen difference in L;
  - the scale slope.
- The synthetic world (E2) predicts deterioration late: L > 0.

**H3, unseen NEWCONCEPT findings.** Prediction: flat or rising, L ≥ 0 and F ≥ 0.

- Falsified if the CI of L (or of F) lies entirely below 0.
- We also test NEWCONCEPT − COMB in L and in F.
- E2-style "selection worse than chance": report mean P(true | set) at 143k against 0.2, and its change from 33k.
  This is descriptive, since the level depends on how the items were built.

**H4, derivable controls.** F < 0 (they improve).

- Supported if the CI excludes 0.
- Also a scale slope < 0.

**Secondary, not confirmatory:**

- Spearman correlation, across unseen items, between L (and F) and the precursor-exposure covariates:
  - log10(1 + count(key AND core(true)));
  - log10(1 + the geometric mean of the precursor-term counts).
- Field breakdown (ml, physics/astro, bio, math), descriptive.
- The pre-registered sensitivity analysis (alt-seen items removed).

**Multiplicity.** There are four headline hypotheses, so we report unadjusted 95% CIs and flag any verdict that
would flip at Bonferroni 98.75%.
