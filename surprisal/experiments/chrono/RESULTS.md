# Discovery-distance time series on chronologically consistent LMs (E7/E8 pilot)

_Status: **final** (all 26 vintages 1999–2024, E8 on ChronoGPT-2024 and Qwen2.5-1.5B). Reproduce: `pipeline_stream.py` → `analyze.py` → `plots.py`._

## 1. Models: what the vintages actually are

Sources: the model card for `manelalab/chrono-gpt-v1-YYYY1231` and He, Lv, Manela & Wu, *Chronologically Consistent LLMs*, arXiv:2502.21206v3.

- **Architecture.** A modded-nanoGPT decoder with 1.55B params, 52 layers (26 "encoder" + 26 "decoder" with U-net skips), d=1536, 12 heads, rotary, QK-norm, value embeddings, logit soft-cap 15·tanh(x/15). Context 1792. GPT-2 tokenizer (tiktoken `gpt2`, vocab padded to 50304). Weights ship as fp32 `pytorch_model.bin` (7.4 GB). We run them in bf16, which matches the reference forward pass: it casts every Linear weight and the embeddings to bf16 anyway.
- **Training is a chain, not independent models.**
  - ChronoGPT-1999 was trained **from scratch** on ~7B tokens of pre-2000 text (web archive, news, scientific publications, open-source; filtered with the FineWeb-edu classifier) for ~10 epochs, 71B tokens in total.
  - **Each vintage t ≥ 2000 is the t−1 model continued on text from year t.** Across 2000–2024 this adds 65B tokens in total.
  - **High-quality Common Crawl is added from 2013 on.** This produces a visible break in validation loss (paper Fig. 2).
  - Consequences for us:
    - (i) A vintage's knowledge of year-t events comes mostly from **one year of continued training**. Later vintages also see retrospective text, so uptake can be gradual after Y.
    - (ii) Forgetting and recency effects are possible.
    - (iii) The per-year data volume and mixture vary, and there is a mixture change in 2013.
    - (iv) Vintages are not independent samples, so adjacent-year differences are the natural unit.
- **The paper's own leakage check.** Next-token predictions of US presidents and of event keywords (Enron, SARS, Brexit, COVID, ChatGPT) give 0/76 correct post-cutoff.

## 2. Measurement

- **Item.** A shared prefix (2 paraphrases) followed by a slot. The slot is filled with the true content or with 4 matched, plausible-but-false alternatives. The context is `<|endoftext|>` + prefix. Only the slot tokens (through the final period) are scored.
- **Contrastive surprisal.** ΔS_t = S_t(true) − S_t(alts), with S(alts) = −log2 mean_j 2^{−S_j}. The result is in bits, and **lower means the true content is favoured**. Since ΔS = −log2[P(true)/mean P(alt)], vintage-wide fluency or vocabulary drift cancels to first order. We also report P_t(true | {true, alts}), where chance is 0.2.
- **Item categories.**

  | Category | n | What it is | Expected curve |
  |---|---|---|---|
  | discovery | 39 | Y = 2001–2020; ML, physics, astro, math, bio | test case |
  | pre2000 | 9 | discoveries before 1999 | flat and low |
  | timeless | 10 | timeless facts | flat |
  | news | 13 | World Cup winners, US elections, Brexit, Pluto, Wuhan | jump at the event year |
  | announced | 7 | Olympic / World Cup hosts | jump at the **announcement** year, not the event year |

  The `announced` category tests whether the method tracks *information* date.
- **Item labels.**
  - Each discovery carries an a-priori label written before any scoring: `anticipated` = the true content was the leading prediction before Y; `surprise` = otherwise.
  - Guessability is flagged two ways, both fixed before the full sweep was seen:
    - a priori: `word2vec`, `scaling`, `green_tao`;
    - from data: mean P(true | set) ≥ 0.4 over vintages k ∈ [−8, −2].
- **Statistics (per item; k = t − Y).**
  - Pre-trend slope b: OLS over k ∈ [−8, −1].
  - Window jump J2 = mean ΔS(k ∈ {0, 1}) − mean ΔS(k ∈ {−2, −1}).
  - Trend-adjusted jump J = mean ΔS(k ∈ {0, 1}) − the pre-trend extrapolated to k = 0.
  - A least-squares single change-point τ̂.
  - A placebo J2 at fake years |Y' − Y| ≥ 3.
  - Aggregates use an item bootstrap (4000 resamples).
  - We also report a "detrended" variant that subtracts the calendar-year mean ΔS of the controls.
- **E8, prompted cutoff.** The 2024 vintage, and separately Qwen2.5-1.5B (MLX), score the same items with the header "The following was written in the year {y}." for y = 1999…2024. The resulting curve over y is analysed exactly like the true-vintage curve.

## 3. Results (all 26 vintages)

Sources: `results/summary.json`, `results/item_fits.csv`, `figs/fig1–4`. All 95% CIs come from an item bootstrap. ΔS is in bits; negative means the vintage favours the true content more.

**Sanity checks: the measure tracks the information date.**

| Group | Pre-registered window W | J2 | Event study W |
|---|---|---|---|
| News (n=13) | −3.7 [−6.2, −1.6] | −3.2 [−5.5, −1.3] | −4.1 [−6.5, −1.9]; β1 = −4.3 |
| Announced hosts (n=7) | −1.8 [−3.0, −0.5] | — | rises at the **announcement** year, not the event year |

W is the per-item mean ΔS over k ∈ {0..2} minus the mean over k ∈ {−3..−1}. The event-study columns use a regression with item and vintage fixed effects, with k = −1 as reference.

**(a) E7: the cutoff step for discoveries.**

| Group | W (per item) | Event-study W | Event-study coefficients |
|---|---|---|---|
| Unguessable discoveries (n=31) | −3.1 [−4.3, −2.0] | −2.9 [−4.1, −1.8] | β0 = −1.5 [−2.3, −0.7], β1 = −2.6, β2 = −3.9, β≥4 = −5.9 [−9.1, −3.3] |
| Guessable discoveries (n=8) | −1.2 [−3.0, 0.3] | −0.85 [−2.4, 0.6] | — |

- For unguessable discoveries there is a real step at Y, followed by continued gradual uptake over several years. The year-Y vintage absorbs only about a quarter of the eventual change.
- The guessable group is green_tao, gw_bbh, m87, pentaquark, sars_cov, scaling, sgrA_mass and word2vec. Their pre-Y P(true) is already ≈0.66, i.e. a low snapshot distance S*, and they show no significant step.

**Is there an approach before Y?** No reliable evidence.

| Measure | Estimate |
|---|---|
| Pre-slope, per item, excluding 1999 | −0.20 bits/yr [−0.45, 0.07] |
| Event-study pre-slope over k = −5..−1 | −0.24 [−0.65, 0.16] |
| Pre-only placebo J2 | −0.31 [−0.87, 0.35] |

- Prefixes do become more familiar before Y (−0.84 bits/yr), but that is uncorrelated with the ΔS pre-slope (ρ = 0.06, n = 34).
- Individual items with steep pre-Y declines exist (alphafold, transformer, alphago, crispr; see fig3). Others are flat, then cliff (higgs, zika, zhang_gaps, alexnet).

**(b) ML vs non-ML pre-slope.**

| Comparison | ML − rest | p |
|---|---|---|
| field = ml, unguessable | −0.20 bits/yr [−0.67, 0.25] | 0.40 |
| field = ml, all discoveries | −0.05 | 0.83 |
| alphafold counted as ML, unguessable | −0.42 [−0.92, 0.04] | 0.08 |

There is a suggestive tendency for ML results to be "approached" more gradually, but it is not significant and it hinges on one item.

**(c) The 2013 Common Crawl break.**

| Control quantity | 2013–18 mean minus 2005–12 mean |
|---|---|
| ΔS | +0.01 [−0.44, 0.44] |
| P(true) | −0.01 |
| Prefix surprisal | −0.46 [−1.04, 0.11] |

- The prefix-surprisal shift is −0.46 bits [−1.04, 0.11]: a small fluency gain, not significant. Placebo breaks give between −0.89 and +0.82, so 2013 is not special.
- The contrastive measure is insensitive to the mixture change.
- The control calendar slopes are flat: timeless −0.08 [−0.17, 0.01] bits/yr, pre-2000 +0.02.
- Only the 1999 base vintage is anomalous (weak on timeless facts). The vintage effects absorb it.

**E8: prompted cutoffs.** Header used: "The following was written in the year t".

| Model | Discoveries J2 | News J2 | Pre-slope |
|---|---|---|---|
| ChronoGPT-2024 | −0.00 [−0.05, 0.04] | −0.08 [−0.21, 0.05] | — |
| Qwen2.5-1.5B | −0.11 [−0.20, −0.03] | −0.27 [−0.66, 0.04] | ≈ −0.07 bits/yr |

Prompted dates move ΔS by at most ~0.1–0.3 bits, against a 3–4 bit true-cutoff step. **A prompted cutoff does not simulate ignorance.**

**Reliability.** The median correlation of ΔS_t between the two paraphrases across vintages is 0.86 for discoveries. **Engineering.** Vintages 2000–2004, 2006–2007, 2009, 2011, 2015, 2017, 2019, 2021 and 2023 were streamed straight to the GPU (`stream_fetch.py`) because disk was short. This path was validated bit-exact against the fp32 `.bin` path on 2022 (max |Δlog p| = 0).

## 4. Caveats

- **Vintages form one continued-training chain.**
  - Adjacent vintages share most of their weights.
  - The 1999 base model is much weaker: timeless P(true) is often below 0.5.
  - High-quality Common Crawl enters in 2013.
  - Vintage FE and the controls absorb calendar-level shifts, but not item-specific ones.
- **Lagged uptake.** Year Y gets one year of continued training, so the size of the "jump" depends on how quickly coverage accumulates, not only on what was known.
- **Small groups.** The guessable split is based on the data, the anticipated label has only 7 items, and the ML group has 10.
- **Slot strings differ in token length and prior plausibility.** The within-item time series cancels a constant bias, but not an interaction between vintage and length.
- **Some prefixes name entities that only exist close to Y** (e.g. TRAPPIST-1, LHCb). Pre-Y comprehension changes are a confound; the prefix diagnostic suggests the effect is small.
- **Y is the earliest public report.** Preprints, rumours (for example the Higgs hints in Dec 2011) and announcements can leak earlier.
