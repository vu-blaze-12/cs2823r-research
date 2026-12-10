# Countdown probe of the hint-value theory: results

**Status:** complete pilot, **n = 24 instances**, Qwen2.5-1.5B-Instruct. The run was stopped at 24 of the 40 selected instances because of GPU contention on the shared machine; it is resumable with `run_main.py`. A preliminary scale comparison (0.5B and 3B-4bit, 5 shared instances, 4 arms) is at the end.

Theory references (T1, T2, Lemma A, §3, §6) are to `notes/theory.md` v2.

## Setup

**Model and decoding**
- Model: `mlx-community/Qwen2.5-1.5B-Instruct-bf16` (bf16), run with MLX on an M5.
- Sampling: T = 1, pure softmax, no top-p, top-k or min-p, no repetition penalty.
- Decoding uses our own loop (`lm.py`): prefill once, tile the KV cache, then decode in lockstep. The sampled distribution is therefore the same one we score by teacher forcing.
- Teacher forcing: one forward pass over `template + question + assistant opener + hint`.
  - The hint is tokenised jointly with the templated prompt and then sliced out.
  - We assert that the slice boundary is clean.

**Protocol M**
- System prompt plus a user prompt. The user prompt gives the rules and a one-shot example with 3 lines of the form `a op b = c`, then `Answer: <expr>`. It ends with "Begin directly with the first step".
- One attempt per trajectory.
  - We first tried a multi-attempt prompt ("Not X. Try again.").
  - On a budget-192 screen (17 instances, 32 samples each), 13 of 14 successes still came in the first attempt (answer at token ≤ 37), while retries hit 25–45% truncation.
  - We switched to the single-attempt protocol.
- Budget: **96 assistant tokens in total. Forced hint tokens count against it.** The prompt-hinted arm gets the full 96 tokens, because its hint is not in the trajectory.
- Success D: the last `Answer:` line parses to an expression that uses exactly the multiset of the four numbers and equals the target. Arithmetic uses exact fractions (`countdown.py`).

**Instances**
1. Generated 460 solvable instances in four strata: small, mixed and big numbers, plus an "easy" additive stratum (`make_instances.py`).
2. Screened 70 of them with 48 samples each at budget 96 (`screen.py`). 36 of the 70 had 0/48 successes: the model is weak at Countdown.
3. Stratified selection on the screen (`select_instances.py`). Screen samples are not reused in any estimate, which avoids winner's-curse bias.
4. Brute force over all expression trees (rational intermediates) gives, for each instance:
   - the solution set;
   - the set of **valid first operations**: those after which the remaining 3-number state is still solvable.

**Arms per instance** (N in parentheses)

| arm | what is forced / given | N |
|---|---|---|
| U | nothing | 512 |
| h1 | the model's own modal surface form (token-for-token, ending at its own newline token) of its **most frequent valid first op** | 128 |
| h1_pr | the same step in the user prompt (`Hint: start with 9 + 7 = 16`) | 128 |
| h1_p1 | paraphrase: operands swapped (`7 + 9 = 16`), or compact `9+7=16` for − and ÷ | 64 |
| h1_p2 | paraphrase: `First, 9 + 7 = 16.` | 64 |
| h2 | h1 plus the model's modal valid second line (taken from the h1-forced samples) | 96 |
| mis | the model's own surface form of its most frequent **invalid** first op (not the first step of any solution) | 64 |
| h1r | a uniformly random *other* valid first op, in canonical form | 64 |

**Semantic and observational quantities** (from the 512 U samples)
- Idea event `[X]`: the first line is step X, up to commutativity and spacing. 86% of U samples start directly with a step line.
- A looser event ("first parsed step anywhere") changes the results below by ≤ 0.05 bits.
- `π̂(X) = P̂([X] | q)`, `S_sem = −log2 π̂`.
- Semantic necessity `ν̂(X) = P̂([X] | q, D)`.
- Observational value `V_obs = log2 ν̂/π̂`, which is the T1 identity applied to the empirical distribution.

**Statistics**
- Clopper–Pearson intervals for p.
- Percentile bootstrap for V (2000 resamples, binomial per arm).
- Instance-level bootstrap for means across instances.
- One-sided 95% bounds when an arm has 0 successes.
- Observational-versus-forced comparisons use a Cochran–Mantel–Haenszel (CMH) test stratified by instance.

## Results (n = 24; p̂(D|q) ranges 1/512 – 129/512, mean 0.040)

The figures are `fig1_value_vs_semantic_1.5b.png`, `fig2_obs_vs_int_1.5b.png`, `fig3_A1_and_IS_1.5b.png`, `fig4_ladder_bestofN_1.5b.png` and `fig5_scale.png`. Per-instance numbers are in `results_1.5b.json`; cross-instance numbers are in `summary_1.5b.json` and `summary_scale.json`.

### 0. Sanity and protocol checks

- **Truncation per arm.** All arms are under 10%. S(D|q) reflects reasoning failures, not length cut-offs.

  | arm | U | h1 | h1_pr | h1_p1 | h1_p2 | h2 | mis | h1r |
  |---|---|---|---|---|---|---|---|---|
  | truncation | 6.8% | 1.0% | 4.7% | 0.4% | 8.3% | 0.4% | 0.7% | 1.0% |

- **Prefix-conditioning equals intervention.** This is the assumption behind applying T1 to prefixes.
  - Rung 1: unhinted samples that happen to begin with exactly h1's tokens (266/1792 successes) versus h1-forced samples (421/3072). CMH p = 0.83, common odds ratio 0.98.
  - Rung 2: h1-forced samples whose second line equals h2's tokens, versus h2-forced samples. CMH p = 0.82, odds ratio 0.97.
  - **Caveat (Simpson's paradox).** Pooling raw counts instead gives a spurious violation at rung 2 (254/642 vs 660/2304, Fisher p = 2e-7). Items where the line is common are also items where it succeeds more often.
- **Teacher-forced S_string agrees with the sampler.** For h1, S_string minus the empirical surprisal of the exact token prefix is **+0.13 bits [0.03, 0.25]**.

### (i) V ≤ S_string: holds, and is *not* vacuous for hints in the model's own format

- The bound held in **93/95** (instance, hint) pairs. Both exceptions are c329, where p0 = 3/512 and the CI covers the bound.
- Median S_string by hint:

  | hint | median S_string |
  |---|---|
  | h1 (model-native) | 3.6 bits |
  | h1_p1 | 6.7 bits |
  | h2 (two lines) | 5.8 bits |
  | h1r | 7.8 bits |
  | **h1_p2 ("First, …")** | **32.8 bits** |

- For the model's own one-line form, S_string − S_sem = **0.56 bits [0.38, 0.74]**.
- **String-level necessity** of h1 (the fraction of U successes whose tokens begin exactly with h1) is **0.38 [0.27, 0.50]**. Semantic necessity is 0.53 [0.41, 0.65].
- **This qualifies theory v2 §1.** "String-level necessity ≈ 2^−hundreds" is right for sentence-length natural-language hints and for non-native forms (h1_p2 pays ~30 style bits). It is wrong for short hints in the model's own register, where the string bound is nearly tight.

### (ii) Semantic bound (Lemma A with E = [X]), efficiency, paraphrase slack

- **V(h1) ≤ S_sem(h1) holds in 19/22** instances with finite values. All 3 exceptions are within their CI:

  | instance | V [95% CI] | S_sem |
  |---|---|---|
  | c288 | 1.05 [0.46, 1.60] | 0.89 |
  | c329 | 2.4 [0, 4.6] | 1.2 |
  | c318 | 4.3 [1.4, 5.2] | 3.8 (p0 = 1/512) |

- For h1r the bound holds in **13/13**.
- Means across instances:

  | quantity | mean [95% CI] |
  |---|---|
  | V(h1) | 1.85 [1.30, 2.38] bits |
  | S_sem(h1) | 2.81 [2.39, 3.21] bits |
  | π̂(h1) | 0.18 |
  | ν̂(h1) | 0.55 [0.42, 0.67] |

- **Efficiency V/S_sem: median 0.76 (IQR 0.49–0.90).** For the model's most frequent valid first step, about three quarters of the idea-surprisal turns into value.
- **Paraphrase slack** Δ̂ = log2 f(t)/f([X]), where f([X]) is the observational success rate given the class, i.e. a mixture over the model's own surface forms:

  | form | Δ̂ [95% CI] |
  |---|---|
  | native | +0.11 [−0.20, 0.47] |
  | swapped / compact | −0.13 [−0.72, 0.50] |
  | "First, …" | +0.30 [−0.20, 0.84] |

- **Paraphrase invariance holds at this resolution**, even though "First, …" costs ~30 extra string bits. V tracks the idea, not the string.

### (iii) V vs −log ν

- V_obs = S_sem + log2 ν is an identity.
- Across instances, corr(V(h1), log2 ν̂) = 0.22: V varies as much through S_sem as through ν.
- **Trap steps.** In 3 instances (c163, c149, c318), the model's most frequent valid first step has ν̂ = 0: none of the 7, 4 and 1 successes use it. The step lies on a solution path, but the model rarely finishes from it.
  - Forced V = −0.8 and 0.0 for c163 and c149.
  - For c318, V = +4.3 while ν̂ = 0/1. That is the noise of a single success.

### (iv) A1 (prompt vs prefix placement) fails, beyond non-compliance

- V(prompt) < V(prefix) in **15/20** instances. Mean gap **−0.61 bits [−1.17, −0.05]**.
- Pooled: 421/3072 succeed when prefix-forced, 265/3072 when prompted (0.67 bits).
- Two sources:
  - The prompted model's first line is h1's op only **75% [71, 80]** of the time.
  - **Even when it complies**, success is 0.097 (225/2310), against 0.137 for prefix forcing (421/3072).
- Putting the hint in the prompt changes downstream behaviour, not just the start.
- For this model and task, prompt placement *understates* the interventional value by ~0.6 bits.

### (v) Interventional vs observational value

- V_int(h1) − V_obs([X]) = **+0.07 bits [−0.29, 0.42]**, with corr 0.78 across instances (fig 2).
- Forcing a step is worth what the model gains when it reaches that step itself. T1, the prefix = intervention identity and paraphrase invariance together predict this, and it holds.

### (vi) Ladder T2

- Decomposition (fig 4a): S(D|q) = V(h1) + V(h2|h1) + S(D|q,h2).
- Means across instances:

  | term | mean [95% CI] |
  |---|---|
  | V(h1) | 1.85 bits |
  | V(h2\|h1) | 1.25 [0.70, 1.82] bits |
  | V(h2) | 3.07 [2.46, 3.69] bits |
  | S(D\|q) | ~5.5 bits |

- With MC estimates, T2 adds up by construction (telescoping). Its non-trivial content is the rung-wise prefix consistency in §0, which passes.
- V(h2|h1) ≤ S_string(h2|h1) holds in 17/20 (mean S_string(h2|h1) = 2.68 bits).
  - The exceptions are c163 and c109, where p(D|h1) ≤ 0.04 so V(h2|h1) is noisy, and c444, with a 0.15-bit excess.
- Second-line semantic necessity given h1: ν̂ = 0.48; prior π̂ = 0.21.

### (vii) Best-of-N exchange

- Exact algebra: Δlog2 N½ = V + δ(p_h) − δ(p0). It was checked on the data:
  - all **96/96** hints with V ≥ 0 and p_h ≤ ½ fall in [V, V + 0.471];
  - all **13/13** with V < 0 fall in [V − 0.471, V].
- **Correction to theory v2 §3.** "A hint saves at least its value" holds only for helpful hints. A harmful hint costs *at least* |V| doublings.
- The safe statement is |Δlog2 N½ − V| ≤ 0.471 for p0, p_h ≤ ½.
- Points with p_h > ½ (hollow in fig 4b) leave the band, as expected from saturation.

### Misleading and random-valid hints

- **Misleading (mis): 0/1536** successes pooled over 24 instances. These are the model's *own* most frequent invalid first steps (π̂ mean 0.15).
  - Pooled one-sided 95% bound: p(D|q,mis) ≤ 0.0020, against mean p0 = 0.040.
  - So **V(mis) ≲ −4.3 bits** on average. Under the single-attempt protocol, the model never backtracks.
- **Random valid first op (h1r): V < 0 in 15/24** instances, even though each h1r is the first step of some solution. Median S_sem(h1r) = 6.7 bits.
  - Validity is not usefulness. A correct but unfamiliar step pushes the model off the paths it can finish.
  - Lemma A is never violated (13/13 finite).

### A1-free importance-sampling estimate (theory §6)

- Setup:
  - Proposal Q: the prompt-hinted model.
  - Weights: P(z|q)/Q(z), both by teacher forcing on the sampled token IDs including EOS. Only successes need weights.
- Results:
  - log2(p̂_IS/p̂0) = **−1.84 [−2.66, −1.06]**.
  - Median ESS among successes ≈ **3.6**.
  - 3 instances have no prompt-hinted successes at all.
- The estimator is unbiased, but here it is heavy-tailed and *typically* underestimates.
  - Q concentrates on the h1 route.
  - The ~45% of success mass on other routes (1 − ν) arrives only through rare, large-weight samples.
- This matches the theory's own diagnostic: RelVar = exp D₂(P(·|D) ‖ Q) − 1 is large whenever ν(h) < 1.
- As implemented, it is **not a usable A1-free estimator**. Next step: a defensive or multiple-importance mixture (balance heuristic with the U samples), where every term is ≤ 1/n_U.

## Scale comparison (0.5B and 3B vs 1.5B): preliminary, 5 shared instances

**Setup**
- Shared instances: c290, c433, c288, c444, c163, the first 5 of the 1.5B selection. The run was stopped at 5 of a planned 10 because 3B steps took 5–20 min per instance under contention.
- Arms: U (512), h1 (128), h1_pr (128), h2 (96).
- h1 and h2 are each model's *own* modal valid steps.
- The 3B is `Qwen2.5-3B-Instruct-4bit`, so scale is confounded with quantisation.
- Output: `fig5_scale.png`, `summary_scale.json`.

**0.5B: fails the protocol, so distance is dominated by format, not reasoning**
- Only ~4% of samples start with a step line, and 87–97% are truncated at 96 tokens.
- 0/512 successes on all 5 items, so S(D|q) > 7.4 bits (censored).
- Prefix-forcing its own modal step line gives a few successes:
  - c444: 8/128, so V ≥ 3.4 bits;
  - c288: 1/128.
- Prompt hints give none (0/640).
- This is not a usable test of the theory at this budget.

**3B (4-bit) vs 1.5B**

| | 1.5B | 3B-4bit |
|---|---|---|
| first-op entropy of U (bits) | 2.0–4.0 | 1.0–2.2 |
| samples starting with a step | ~88% | 100% |
| ν̂(h1) | 0.58 | **0.96** (1.00 on 3 of the 4 items with k0>0; c444: 0.86) |
| S(D\|q) per item (c290, c433, c288, c444, c163) | 2.0, 2.9, 3.1, 5.1, 6.2 | 1.7, 3.2, **8.0**, **6.2**, **>7.4** |
| residual S(D\|q,h2) mean | 1.28 bits | **0.02 bits** (p(D\|h2) ≥ 0.97 everywhere except c163) |
| V(h1) ≤ S_sem(h1) | 4/5 | 2/3 (c444: V = 5.8 vs S_sem 5.4–5.6, k0 = 7) |
| U truncation | 5–10% | 2–42% (c163: 42%, c433: 20%) |

- Distance does **not** fall uniformly with scale: 3B is *further* from c288, c444 and c163.
- The 3B samples a much narrower set of first ideas. When its favourite valid first step works, it finishes almost surely (ν ≈ 1). When it does not, the model is stuck: on c288 its modal first step `10 * 5 = 50` gives 0/128 when forced, while the prompted model gets 31/128.
- **Where scale helps:** given the first two steps, 3B essentially never fails the last step (residual ≈ 0). 1.5B still fails ~40% of the time.
- **Where scale does not help:** finding the first step.
- So, on these 5 items, scale moved the distance budget from *execution* bits to *idea* bits. In T2 terms, S(D|q,h2) → 0 while V(h1) + V(h2|h1) did not shrink.
- This is suggestive only, given the n and the 4-bit confound. It is in the spirit of T-A.3 (imitation sharpening collapses exploration), but it is **not** a test of it.

## Caveats and failures

- **Small model, narrow p-range.** Qwen2.5-1.5B is weak at Countdown: half of the screened items had 0/48.
  - Selected items span p0 = 0.002–0.25, not up to 0.5.
  - Items with 1–4 successes out of 512 have noisy S0 and V_obs.
- **Per-instance CIs are wide** (±1–2 bits) for the N = 64 arms. The conclusions rest on cross-instance aggregates.
- **h1 is chosen on the U samples** (the modal valid first op). The choice depends on π̂, not on success, but π̂(h1) and V_obs(h1) reuse those same samples, so the selection is mild. h1r is the unselected control.
- **The idea event is not exactly a prefix event** for the 14% of U samples that start with a preamble. We report the strict first-line version.
- **The one-attempt protocol makes misleading hints maximally harmful.** With a retry protocol, V(mis) would be less extreme. We did not run that, for lack of compute.
- **Shared machine.** About 6 concurrent GPU jobs across agents crashed the machine once during screening. Afterwards all GPU work went through `gpulock.py`, with MLX memory capped at 8 GB. Contention slowed the main run about 3–5×, which is why it stopped at 24/40.
- **Discarded data.** The first screen (multi-attempt prompt, budget 192, seeds from Python `hash()`, so not reproducible) is kept as `data/screen0_1.5b_budget192.jsonl` but not used. All later seeds are deterministic (crc32 of the instance id).

## What surprised me

1. **A native one-line hint has small, nearly tight string surprisal**: S_string ≈ S_sem + 0.56 bits, and string-level ν ≈ 0.38. The claim that "string bounds are vacuous" needs the qualifier "for hints that are not in the model's own register".
2. **The model's most frequent valid first step is an efficient hint (V/S_sem ≈ 0.76), but a random valid first step usually hurts.** In Countdown, being on *a* solution path is nearly irrelevant to hint value. What counts is being on a path *this model* can finish. The same holds for "trap" steps, where ν = 0 despite validity.
3. **A1 fails, and in the direction of prompt hints being weaker** (~0.6 bits), not only because the model ignores them.
4. **Pooled observational-versus-forced comparisons are Simpson-confounded.** Without stratifying by item, we would have "falsified" prefix = intervention at p = 2e-7.
5. **The best-of-N corollary is sign-dependent**, as stated above.
6. **Scale (preliminary) did not reduce distance uniformly.** 3B-4bit narrows its first-idea distribution (ν ≈ 1, first-op entropy halves). That makes it *further* from items whose solution needs a first step it does not favour, even though it essentially never fails once given two steps.

## Idea bits vs execution bits across scale (1.5B bf16 vs 3B bf16)

### Pre-registration

Written on 2026-11-22 at 23:40, before any 3B-bf16 data existed.

**Design**
- Instances: the 24 instances of the 1.5B pilot.
- Models: Qwen2.5-1.5B-Instruct-bf16 (existing data) and Qwen2.5-3B-Instruct-bf16 (new). Same prompt, same 96-token budget, T = 1.
- Arms per model:
  - U (512);
  - own h1 (128);
  - own h2 (96), being h1 plus the model's modal valid second line given h1;
  - **cross arm hx (128)**: the *other* model's h1, forced.
- Seeds are crc32(instance id) + arm offset for both models. These are common random numbers: they correlate the two models' estimates mildly, which is harmless for paired differences.

**Quantities** (per model and instance; T2 with the model's own ladder)
- **Execution bits** E = S(D|q,h2).
- **Idea bits** I = S(D|q) − S(D|q,h2) = V(h1) + V(h2|h1).
- **First-op entropy** H = plug-in entropy (bits) of the first-line step's operation over the U samples whose first line is a step.
- ν(h1) = P̂(first line = h1's op | success, U).
- All S use Jeffreys-smoothed p̃ = (k+½)/(n+1), so k = 0 stays finite. The number of k = 0 cells is reported.

**Tests**
- Paired differences Δ = 3B − 1.5B across the 24 items.
- Two-level bootstrap with 4000 resamples: resample instances, then redraw each k ~ Binomial(n, p̂) within instance. Plus a Wilcoxon signed-rank test on point estimates.

**Hypotheses**

| | prediction | confirmed if |
|---|---|---|
| H-exec | ΔE < 0 | 95% CI excludes 0 |
| H-idea | ΔI is not negative | 95% CI lower end > −0.5 bits. "Rises" if the CI excludes 0 from above |
| H-ent | ΔH < 0 | 95% CI excludes 0 |

**Cross-arm readouts**, on items where the two models' h1 differ in operation:
- (a) *Execution, holding the idea fixed*: S_3B(D|q,h1^{1.5B}) − S_1.5B(D|q,h1^{1.5B}), and the same with h1^{3B}. Negative means 3B executes a given first idea better.
- (b) *Idea preference*: S_3B(D|q,h1^{3B}) − S_3B(D|q,h1^{1.5B}). Positive means the 3B's own favourite first step is worse for it than the 1.5B's.

### Results

24 paired instances. Figure: `fig6_idea_vs_exec_1.5b_vs_3b16.png`. Numbers: `summary_idea_exec_1.5b_vs_3b16.json`. Code: `idea_exec.py` (reruns via `run_idea_exec.sh`).

**Paired differences** (Δ = 3B − 1.5B, in bits; CI = 95% two-level bootstrap; p = Wilcoxon signed-rank)

| quantity | 1.5B | 3B | Δ [95% CI] | p | verdict |
|---|---|---|---|---|---|
| S(D\|q) | 5.57 | 5.99 | +0.42 [−0.81, +1.60] | 0.62 | no change in total distance |
| **execution E = S(D\|q,h2)** | 3.11 | 2.22 | **−0.89 [−2.40, +0.48]** | 0.29 | H-exec **not confirmed**: right sign, CI includes 0 |
| **idea I = V(h1)+V(h2\|h1)** | 2.46 | 3.77 | **+1.31 [−0.20, +2.76]** | 0.067 | H-idea "does not fall" **confirmed** (lower end > −0.5); "rises" not confirmed |
| V(h1) | 1.68 | 1.84 | +0.16 [−0.76, +1.13] | 0.86 | |
| V(h2\|h1) | 0.77 | 1.93 | +1.16 [−0.18, +2.50] | 0.089 | |
| **first-op entropy H** | 3.69 | 1.74 | **−1.95 [−2.20, −1.70]** | 1e-7 | H-ent **confirmed** |
| ν(h1) (n = 19 with k0 > 0) | 0.56 | 0.75 | +0.20 [0.00, +0.38] | 0.03 | 3B's successes concentrate on its modal idea |

Cells with k = 0, Jeffreys-smoothed: 1.5B has 0 in k0 and 4 in k2; 3B has 5 in k0 and 3 in k2.

**Cross-model hints (hx)**
- On 19 of 24 items the two models' h1 are different operations.
- Positive numbers below mean higher S(D|·), i.e. harder.

| readout | mean [95% CI] | p |
|---|---|---|
| execution of the 1.5B's idea: S_3B(D\|h1^1.5B) − S_1.5B(D\|h1^1.5B) | −0.62 [−1.85, +0.53] | 0.46 |
| execution of the 3B's idea: S_3B(D\|h1^3B) − S_1.5B(D\|h1^3B) | −0.07 [−1.34, +1.27] | 0.65 |
| 3B idea preference: S_3B(D\|own h1) − S_3B(D\|1.5B's h1) | +1.09 [−0.44, +2.74] | 0.22 |
| 1.5B idea preference: S_1.5B(D\|own h1) − S_1.5B(D\|3B's h1) | −0.55 [−1.65, +0.61] | 0.33 |

**Reading**
- Scale did not shorten the distance to these items: S(D|q) is unchanged.
- The 3B samples a much narrower set of first ideas: entropy halves, from 3.7 to 1.7 bits, which is the only decisive effect.
- The 3B's budget shifts toward idea bits, and execution bits shrink, but neither shift is significant at n = 24.
- **Striking single items.** The 3B is almost entirely stuck on its favourite opening, and the 1.5B's first step unlocks it:
  - c433: the 3B opens with the invalid `12 * 12` in 489/512 samples, so U = 0/512. Forcing the 1.5B's `7 * 12 = 84` gives 70/128.
  - c329, c444 and c109 behave similarly.
  - Other items go the other way: c009, c400 and c227.
- Averaged over items, "the 3B prefers worse first ideas" (+1.1 bits) and "the 3B executes a given idea better" (−0.6 bits) both point the hypothesised way, but neither is significant.

**Caveats**
- **Items were selected with the 1.5B's screen** (strata 3 easy, 9 mid, 9 hard, 3 zero). This favours the 1.5B and can inflate the 3B's idea bits.
- Jeffreys smoothing caps k = 0 cells at about 8–10 bits.
- The "same-op" cross pairs differ only in surface form, yet sometimes differ by 1–3 bits (e.g. c375 on the 3B). So surface-form sensitivity is larger for the 3B than the paraphrase test on the 1.5B suggested.
- The 7B was not run.
