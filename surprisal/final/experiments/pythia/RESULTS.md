# Discovery distance under known training data: Pythia-deduped

_Status: complete, with all pre-registered sizes and steps. The pre-registration is [`PREREG.md`](PREREG.md),
written before any checkpoint was scored. Reproduce with: `items.py` → `verify.py` → `score.py` (through
`gpulock.py`) → `analyze.py` (`--norm` for the exploratory variant) → `plots.py`._

## Question

When a model's training data is known exactly, does more training or more scale make it better or worse at
anticipating findings that are verifiably absent from that data? We ask this separately for combinational (COMB)
findings and for findings that need a concept coined after 2020 (NEWCONCEPT).

## Setup

- **Models.** pythia-{160m, 410m, 1b, 1.4b, 2.8b}-deduped at steps {1k, 4k, 16k, 33k, 66k, 100k, 143k}, giving
  **35 checkpoints**. Each was downloaded, scored and deleted in turn. Training data is the deduplicated Pile
  (around 2020).
- **Numerics.** Weights are stored in fp16 and computed in fp32 layer by layer. This is bit-identical to full fp32
  (max |Δ| = 0.0000 nats on 1.4b), at fp16 memory cost (≤ 7 GB).
  - Pure fp16 on MPS was measured to add 0.41 bits (160m) and 0.04 bits (1.4b) of mean |ΔS| error.
  - fp16 with eager attention gives NaN; bf16 is worse (3.1 bits).
- **Upstream data bug, found and fixed.** For pythia-1b-deduped and pythia-1.4b-deduped, `pytorch_model.bin` has
  the **same sha256 at every `step*` revision**: it is the final model. Only `model.safetensors` differs.
  - The first 1.4b pilot pass used `.bin`, so all 7 "checkpoints" gave identical scores. Those outputs are
    quarantined in `results/invalid_1.4b_bin/`.
  - 1b and 1.4b were rescored from safetensors. Safetensors at step 143k equals the `.bin` exactly, which confirms
    that the `.bin` is the final model.
  - Each output now carries a weight fingerprint (`wfp`), and the scorer refuses a fingerprint it has already seen.
  - **Anyone using these Pythia `.bin` files for training-dynamics work is affected.**
- **Measure.** This is the chrono measure.
  - ΔS = S(true) − S(alts), with S(alts) = −log2 mean_j 2^−S_j. It is in bits; lower means the true content is
    favoured.
  - Only the slot tokens are scored, in the context `<|endoftext|>` + prefix.
  - 2 prefix paraphrases are averaged. Their reliability is a median r = 0.73 across checkpoints.
  - P(true | set) is also reported; chance is 0.2.
- **Items** (`items.py`, `items.jsonl` with all counts). Each item has a shared prefix with a slot, 1 true fill and
  4 matched false fills.

  | Category | Before verification | Passed | Notes |
  |---|---|---|---|
  | Unseen 2021–2025 findings | 61 | 49 | Tagged before counting or scoring: 43 → 32 COMB, 18 → 17 NEWCONCEPT |
  | Seen (chrono items, before 2018) | 28 | 23 | |
  | Timeless | 10 | 8 | |
  | Derivable (zero-count copying, successor, unit conversion) | 12 | 11 | |

  The unseen items cover ML, astro/physics, bio/medicine and math.

## Zero-count verification

Counts come from infini-gram `v4_piletrain_llama`, the full non-deduped Pile train set. There were about 2.5k
queries, all cached in `counts_cache.jsonl`, sent at ≤ 1 request per 2 s with backoff.

- **Inclusion rule (pre-registered).**
  - Unseen and derivable items need count 0 for (last 3 words of prefix + true fill) in both paraphrases.
  - Seen and timeless items need count(key AND true) > 0.
- **Unseen exclusions (12).** These are chinchilla, instructgpt, superposition, eht_sgra, ebv_ms, crispr_invivo,
  pig_heart, microplastic_blood, omicron, ramsey, kakeya and mckay.
  - Most fail because the true phrase occurs in its local context. For example, "centre of our own galaxy" and
    "the Kakeya conjecture … three dimensions" were already Pile phrases.
  - So the rule removes findings whose wording was already "in the air".
- **Among the 60 included unseen and derivable items:**
  - 26 true fills have count 0 even standalone;
  - 41 have count 0 even with 1 word of context.
- **Alternatives.** 8 COMB items and 1 NEWCONCEPT item have an alternative with a context count above 0. A
  sensitivity analysis drops them.
- **Precursor counts.** These are recorded for every item (key co-occurrence and precursor terms).

## Results

The table gives the pre-registered contrasts. Each is a per-item change, averaged over the 5 sizes. CIs are 95%
item bootstraps (B = 4000). Source: `results/analysis.txt` and `results/summary.json`.

| Group (n) | F: 1k→143k | L: 33k→143k (late) | Late slope (bits/doubling) | Scale slope at 143k (bits/doubling N) | P(true\|set), 33k → 143k |
|---|---|---|---|---|---|
| seen (23) | **−7.15** [−10.58, −4.34] | **−1.22** [−1.75, −0.72] | −0.57 | **−1.63** [−2.09, −1.22] | 0.455 → 0.530 (+0.075 [+0.043, +0.108]) |
| timeless (8) | −4.58 [−5.95, −3.05] | −1.22 [−1.95, −0.54] | −0.58 | −1.20 [−1.82, −0.58] | 0.529 → 0.597 |
| derivable (11) | **−2.13** [−3.46, −0.65] | −0.09 [−0.67, +0.53] | −0.04 | −0.09 [−0.50, +0.32] | 0.490 → 0.512 |
| unseen COMB (32) | −3.47 [−5.68, −1.29] | **−0.53** [−0.89, −0.18] | −0.25 [−0.43, −0.09] | −0.32 [−0.67, +0.04] | 0.107 → 0.103 (−0.004 [−0.027, +0.020]) |
| unseen NEWCONCEPT (17) | −0.75 [−5.24, +2.96] | −0.13 [−0.95, +0.68] | −0.06 | −0.22 [−0.85, +0.47] | 0.147 → 0.166 (+0.018 [−0.030, +0.069]) |

**Late change by size.** These are per-size values of L:

| Group | 160m | 410m | 1b | 1.4b | 2.8b |
|---|---|---|---|---|---|
| seen | +0.00 | −0.72 | −1.06 | −1.93 | −2.38 |
| COMB | +0.06 | −0.55 | −0.33 | −0.38 | −1.43 [−2.39, −0.54] |
| NEWCONCEPT | −0.31 | −0.09 | −0.96 | +0.59 | +0.13 (all n.s.) |

**Fixed-effects model.** ΔS ~ item FE + log2 step × log2 N, with an item-cluster bootstrap.

| Group | log2 step | log2 N | Interaction |
|---|---|---|---|
| seen | −0.98 [−1.38, −0.60] | −1.02 [−1.32, −0.76] | −0.21 [−0.28, −0.15] |
| COMB | −0.40 [−0.68, −0.12] | −0.17 [−0.44, +0.10] | −0.01 |
| NEWCONCEPT | −0.10 [−0.61, +0.37] | −0.21 [−0.58, +0.20] | +0.03 |
| derivable | −0.29 [−0.46, −0.09] | −0.10 (n.s.) | — |

**Between-group differences.**

| Contrast | L | F | Scale slope |
|---|---|---|---|
| COMB − seen | +0.69 [+0.07, +1.30] | +3.68 [+0.10, +7.63] | +1.31 [+0.77, +1.92] |
| NEWCONCEPT − seen | +1.09 [+0.14, +2.02] | — | +1.41 [+0.62, +2.24] |
| NEWCONCEPT − COMB | +0.40 [−0.49, +1.28] (n.s.) | +2.72 (n.s.) | — |

**Sensitivity analysis** (alt-seen items removed):

- COMB (n = 24): L = −0.58 [−0.99, −0.17];
- NEWCONCEPT (n = 16): L = −0.15 [−1.01, +0.65].

The conclusions are unchanged.

**Covariates.** Precursor co-occurrence and precursor-term counts do not predict L or F (|ρ| ≤ 0.13, n = 49). The
standalone count of the true fill predicts the level ΔS(143k) (ρ = −0.55, p < 0.001) and weakly predicts L
(ρ = +0.29, p = 0.04).

**Exploratory, not pre-registered: per-token-normalized ΔS** (`--norm`, `results/analysis_norm_EXPLORATORY.txt`).
COMB true fills are on average 0.95 tokens longer than their alternatives (seen: 0.26; NEWCONCEPT: 0.09), and this
gap correlates with the COMB change F (ρ = −0.48, p = 0.006). Per token:

| Group | F | L | Scale slope |
|---|---|---|---|
| COMB | +0.00 [−0.29, +0.29] | −0.03 [−0.10, +0.03] | −0.02 [−0.07, +0.04] |
| seen | −1.49 [−1.94, −1.01] | −0.33 [−0.46, −0.21] | −0.42 [−0.53, −0.31] |
| derivable | −0.65 [−1.22, −0.15] | — | — |

COMB is flat on every measure, while seen and derivable still improve.

Figures:

- `figs/fig1_trajectories.png`: ΔS against step, per size;
- `figs/fig2_scale.png`: ΔS at 143k against parameters, and the late slope by size;
- `figs/fig3_late_items.png`: per-item late change.

## Verdicts

- **H1 (seen findings improve with training and scale): supported.** F, L and the scale slope are all negative, and
  they survive Bonferroni at 98.75%. Seen findings keep improving late in training, and more so in bigger models.
- **H2 (unseen COMB: anticipation improves or recedes late?): no horizon-like rise.** The pre-registered summed ΔS
  *falls* late: L = −0.53 [−0.89, −0.18], which survives Bonferroni.
  - This falls 0.69 bits less than for seen findings. COMB anticipation does not benefit from scale (slope
    −0.32, n.s.; COMB − seen = +1.31).
  - We do **not** read the fall as real anticipation, for three reasons:
    - P(true | set) is flat, at about 0.10, which is below chance;
    - the fall disappears under per-token normalization (exploratory);
    - it tracks the longer true fills.
  - **Best reading: COMB findings stay at a fixed, below-chance distance throughout training and across a 17×
    range of scale.** There is no improvement in the probability of picking the truth and no late deterioration.
  - The synthetic E2 prediction of late recession (L > 0) is **not** reproduced. Only 10 of 32 items rise late.
- **H3 (NEWCONCEPT flat or rising): supported, in the weak sense of not falsified.** L = −0.13 [−0.95, +0.68] and
  F = −0.75 [−5.24, +2.96]. P(true | set) stays below chance (0.15 → 0.17).
  - There is no worse-than-chance *drift* like E2's selection result. NEWCONCEPT is noisy: n = 17, wide CIs.
- **H4 (derivable controls improve): supported on training.** F = −2.13 [−3.46, −0.65], Bonferroni-robust.
  - The pre-registered secondary scale slope (< 0) is **not** supported: −0.09 [−0.50, +0.32].
  - Derivable items plateau after about 16k steps.

**Bottom line.** With exact training data, training and scale steadily close the distance to findings that are in
the data. Findings verifiably absent from it, whether combinational or new-concept, stay at a constant,
below-chance distance. Imitation neither approaches them nor (at Pythia scale) visibly recedes from them. The gap
between seen and unseen widens with training and scale (COMB − seen and NEWCONCEPT − seen in L and in the scale
slope are all > 0). This is the real-model analogue of the synthetic "combinational falls, gap does not": the
*relative* distance grows. The absolute late recession predicted by E2 is not observed.

## Caveats

- **How the items were built.** The author (an LLM with post-2020 knowledge) wrote both the truths and the
  alternatives, so ΔS **levels** are construction-dependent. Below-chance P(true) for unseen items may reflect
  alternatives that are "more Pile-like", and the length gap is one symptom of this. Inference rests on
  within-item changes, but length or fluency confounds still leak into summed-ΔS changes (see the normalized
  variant). The COMB/NEWCONCEPT tags are one author's a-priori judgement.
- **Counting index.** It is the **non-deduped** full Pile, a superset of the training data. Zero counts are
  therefore conservative, but positive counts (for seen items) may overstate exposure in the deduped training
  data.
- **Tokenizers.** Infini-gram counts Llama-tokenized strings, while Pythia uses the GPT-NeoX tokenizer. Exact-phrase
  zero counts are tokenizer-robust in practice, but word-boundary edge cases are possible.
- **Context window.** Verification uses a 3-word context window plus windowed AND co-occurrence. Paraphrased
  statements of a finding could still exist in the Pile, so "zero occurrences" means zero for these strings.
- **Data cutoff.** Pile components end at different dates in 2020. `long_covid` (term from mid-2020) passed the
  zero-count check but is borderline in date.
- **Power.** n = 32 COMB and 17 NEWCONCEPT items, one model family, one data order. Pythia checkpoints share a
  single training run, so steps are not independent samples.
- **Scope.** The late window is 33k → 143k. Pythia's LR schedule (cosine to 10%) means "late training" is also
  low-LR training.
- **Verification rate.** Verification was slowed to 1 request per 2 s after intermittent HTTP 403s at
  1 request/s. No User-Agent change was made.
