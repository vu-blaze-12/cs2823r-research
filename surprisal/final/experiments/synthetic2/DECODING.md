# Reaction world: does the decoder undo the horizon?

Theory: Corollary 13.1 in `notes/theorems.md`.
- (a) Temperature T rescales the recession rate to about r/T.
- (b) A fixed T has a constant imitation cost.
- (c) Truncation (top-p, top-k, min-p) turns the horizon into a wall: an exactly-zero probability at finite training.

## 1. Truncation: reachability of gap discoveries (Cor 13.1c)

`trunc_eval.py` (CPU, about 30 s per run). A gap item counts as **reachable** under a decoder if at least one solving new-class DEF string survives the truncation at every token. This is necessary for discovery, because gap items cannot be solved without such a DEF. Control: comb items, checked with P_*'s own DEF strings.

Share of the 40 gap items that are reachable:

| step | top-p 0.95 (RW2 / r1 / s2 / r2) | top-p 0.99 | min-p 0.05 | label-smoothed RW2ls, top-p 0.99 |
|---|---|---|---|---|
| 500 | 0.85 / 0.75 / 0.57 / 0.50 | 1.00 / 1.00 / 1.00 / 0.98 | 0.85 / 0.78 / 0.50 / 0.50 | 1.00 |
| 1k | 0.32 / 0.18 / 0.55 / 0.50 | 0.92 / 0.60 / 0.98 / 0.88 | 0.32 / 0.15 / 0.57 / 0.50 | 0.98 |
| 2k | 0.10 / 0.05 / 0.00 / 0.00 | 0.32 / 0.42 / 0.32 / 0.15 | 0.08 / 0.08 / 0.00 / 0.00 | 1.00 |
| 4k | 0.00 / 0.02 / 0.00 / 0.02 | 0.15 / 0.20 / 0.10 / 0.28 | 0.00 / 0.02 / 0.02 / 0.00 | 0.92 |
| 8k | 0.05 / 0.00 / 0.00 / 0.00 | 0.15 / 0.10 / 0.15 / 0.05 | 0.02 / 0.00 / 0.00 / 0.00 | 0.98 |
| 12k | **0.00 / 0.00 / 0.00 / 0.00** | **0.00 / 0.00 / 0.08 / 0.05** | **0 / 0 / 0 / 0** | 0.98 |

Comb items under the same decoders stay reachable: 0.99–1.00 at every step and for every decoder (pooled over seeds).

**Reading.**
- Under standard truncated decoding, imitation training makes every snapshot-gap discovery **unreachable**. No best-of-N budget recovers it, while every recombination stays reachable.
- The early checkpoint has almost all gap items reachable under top-p 0.99.
- Label smoothing removes the wall (it floors unseen tokens at about ε/V) but not the problem. Its search yield at T = 1 still falls 0.83 → 0.27.
  - Recognition is not what fails: the solving share of new-class DEF mass is 0.56 → 0.30, against 0.70 → 0.30 for RW2 (chance 0.04).
  - What fails is execution: smoothing leaks mass at every token of a long trace, so even per-sample comb success is only 0.03–0.10, against 0.99 for RW2.
  - Reachability is necessary, not sufficient.

Recognition, measured as the solving share of new-class DEF mass on gap queries (chance 0.04), by step 500 / 1k / 2k / 4k / 8k / 12k:
- RW2: 0.70 / 0.71 / 0.52 / 0.30 / 0.35 / 0.30
- RW2r1: 0.54 / 0.52 / 0.45 / 0.49 / 0.49 / 0.48
- RW2s2: 0.57 / 0.70 / 0.61 / 0.59 / 0.55 / 0.48
- RW2r2: 0.53 / 0.53 / 0.57 / 0.52 / 0.56 / 0.53

This overall share mixes two stages (`recog_chance.py`):
- a direction filter: 0.91–0.96 at 0.5k vs 0.16 chance;
- within-filter selection: 0.55–0.73 at 0.5k vs 0.24 chance.

Within-filter selection holds or rises to 12k in every run. The overall share falls only in RW2, through leakage to wrong-direction concepts (filter 0.96 → 0.40). The robust effect is suppression of proposing any new-class DEF.

## 2. Temperature (Cor 13.1a,b)

`temp_eval.py`, `run_temp2.sh`, `analyze_temp.py`. Interim, RW2 only:
- At 500 steps, any T > 1 hurts: cov1k 0.85 → 0.35 at T = 1.5, and comb success 0.21 → 0.01.
- At 12k, T = 1.5 moves cov16k 0.21 → 0.63 (comb 0.995 → 0.93), and T = 2 gives 0.84 (comb 0.58).
- From T ≥ 2 at 500 steps, execution fails and every gap estimate is censored.

**Test of the rate prediction, Cor 13.1(a)** (RW2, 1k → 12k, items paired, uncensored only):

| T | ΔS_T, whole discovery | ratio to ΔS_1 | Δ log2 P_T(any new DEF) | ratio to the T = 1 value | predicted ratio, 1/T |
|---|---|---|---|---|---|
| 1 | +10.51 [+8.58, +12.64] | 1 | −6.63 | 1 | 1 |
| 1.5 | +5.89 [+4.65, +7.35] | 0.56 | −3.91 | 0.59 | 0.67 |
| 2 | −0.48 [−1.37, +0.39] | ≈ 0 | −2.14 | 0.32 | 0.50 |

- Temperature slows the recession, in the predicted direction, but by more than 1/T.
- The corollary is exact only for the unseen decision's own logit. The normaliser and downstream terms are bounded by ±log2 V per token, which is loose here: about 6 bits per token, against a 6.6-bit effect.
- At T = 2 the whole-discovery change is dominated by execution. Tempered execution collapses at 1k (comb 0.009) but less at 12k (0.58).
- **Conclusion (superseded):** Cor 13.1(a) is exact once the Rényi term is included; see "Exact decomposition on the proposal line" below. The practical claim rests on the trade-off: temperature is Pareto-dominated by the novelty tilt (§3).

Other seeds, same test (whole-discovery ΔS_T / ΔS_1, 1k → 12k, `analyze_temp.py`):
- T = 1.5: RW2r1 0.56, RW2s2 0.46, RW2r2 0.38;
- T = 2: RW2r1 −0.24, RW2s2 −0.31, RW2r2 −0.46.

All ratios are below 1/T, as the exact Rényi form of Cor 13.1 predicts: training sharpens the distributions, so H_{1/T} falls.

**Exact decomposition on the proposal line** (`renyi_check.py`). For each gap item, take the model's most probable solving DEF line at 1k and split its 1k → 12k change, using `−log2 p_T = (1/T)(−log2 p) + (1−1/T) Σ_k H_{1/T}`. The identity is verified to 3e-6 bits.

| run, T | ΔS_1 | ΔS_T measured | = ΔS_1/T | + Rényi term | ratio (1/T) |
|---|---|---|---|---|---|
| RW2, 1.5 | +12.47 | +7.90 | +8.31 | −0.41 | 0.63 (0.67) |
| RW2, 2 | +12.47 | +5.13 | +6.23 | −1.10 | 0.41 (0.50) |
| RW2s2, 1.5 | +9.75 | +5.93 | +6.50 | −0.57 | 0.61 (0.67) |
| RW2s2, 2 | +9.75 | +3.51 | +4.88 | −1.36 | 0.36 (0.50) |

- On the proposal line, the shortfall below 1/T is exactly the fall in summed Rényi entropy: training sharpens the next-token distributions along the line.
- The larger deviations of whole-discovery ratios (≤ 0.56 at T = 1.5; negative at T = 2) come from execution, where tempered sampling of long traces collapses at early checkpoints.

## 3. Novelty-tilted decoding recovers part of the lost discovery (uses need detection and selection)

**Decoder D_β** (`novelty_tilt.py`, closed form; `tilt_sample.py`, sampling check).
- The first line is drawn from the model's distribution, with every DEF line of a composition **absent from the training corpus** up-weighted by 2^β. The trace then continues by ordinary sampling.
- This needs only corpus statistics (which compositions occur), not gap labels.
- β\* is the largest β that keeps ≥ 99% of comb+base success. It is chosen on comb and base items only.

**Why it should work.** Under Prop 14, imitation suppresses one class-level offset and leaves recognition intact. A single scalar should therefore undo most of the suppression.

| run (final 12k checkpoint) | β\* | comb success, T=1 → D_β\* | gap coverage N=16384, T=1 → D_β\* | gap coverage N=1024, T=1 → D_β\* | 1k checkpoint, T=1 (comb success; cov16k; cov1k) |
|---|---|---|---|---|---|
| RW2 | 8.0 | 0.995 → 0.980 | 0.21 → **0.78** | 0.02 → **0.53** | 0.61; 0.96; 0.80 |
| RW2r1 | 8.5 | 0.978 → 0.964 | 0.19 → **0.73** | 0.03 → **0.53** | 0.60; 0.87; 0.46 |
| RW2s2 | 8.5 | 0.995 → 0.980 | 0.53 → **0.94** | 0.17 → **0.79** | 0.58; 1.00; 0.93 |
| RW2r2 | 8.5 | 0.992 → 0.975 | 0.44 → **0.92** | 0.15 → **0.76** | 0.54; 0.98; 0.77 |

**Sampling check** (`tilt_sample.py --ckpt RW2 --beta 8 --N 256`, 40 items per type, CPU). Observed vs closed form:
- gap: 41 vs 46.2 successes (16/40 items with at least one);
- comb: 10016 vs 10030;
- base: 10229 vs 10227.

The closed form is exact up to sampling noise.

**Reading.**
- With one scalar (β chosen on comb/base items, not gap labels), the final model keeps 98% of its imitation accuracy and recovers part of the early checkpoint's discovery coverage: the absent tilt recovers 57–79% of the gap at N = 16384 and 39–94% at N = 1024. The early checkpoint has that coverage only at about 0.6 comb success.
- Much of the imitation–discovery conflict is therefore a conflict in a class-level prior, not in what the model knows. Caveat: β\* is calibrated on held-out comb/base test items, not training queries.
- **What the tilt exploits** (`tilt_decomp.py`; same β\*; N = 1024; RW2 / r1 / s2 / r2 / t / S). Two signals survive training, and the tilt uses both:
  - **need detection**: when to invent. The final model puts 10–48× more new-class DEF mass on gap queries than on comb or base queries (mean ratio; RW2S 2100×).
  - **selection**: which idea.

  | need signal × selection | RW2 | r1 | s2 | r2 | t | S |
  |---|---|---|---|---|---|---|
  | model need, model selection (full tilt) | 0.53 | 0.53 | 0.79 | 0.76 | 0.67 | 0.80 |
  | model need, uniform selection | 0.29 | 0.25 | 0.65 | 0.60 | 0.54 | 0.62 |
  | flat need, model selection | 0.48 | 0.31 | 0.77 | 0.62 | 0.66 | 0.67 |
  | flat need, uniform selection | 0.14 | 0.05 | 0.21 | 0.18 | 0.25 | 0.18 |
  | untilted, T = 1 | 0.02 | 0.03 | 0.17 | 0.15 | 0.10 | 0.26 |

  - At N = 1024, removing selection costs 0.14–0.29 of coverage, and removing need detection costs 0.02–0.23. With neither, coverage is 0.05–0.25.
  - At N = 16384, coverage saturates and uniform selection already reaches 0.58–0.88, which hides selection's contribution there.
- **Comparison with the propose-early/execute-late hybrid** (sampled, `hybrid_RESULTS.md`), coverage at N = 1024 for RW2 / RW2r1:
  - early checkpoint alone: 0.85 / 0.78;
  - hybrid: 0.73 / 0.53;
  - class tilt: 0.53 / 0.54;
  - absent tilt: 0.34 / 0.36;
  - final model at T = 1: 0.02 / 0.03.

  The tilt's distinctive property is that it needs one model and keeps 98% of that model's imitation accuracy. It does not beat keeping the early checkpoint for proposals.
- The class tilt uses the held-out class's identity, which in this world equals "absent from the corpus". The realistic, label-free version is the absent tilt.
- Temperature is a much worse knob: see `figures/fig_tradeoff.png` and §2. At the final RW2 checkpoint, T = 1.5 gives cov16k 0.63 at comb 0.93, and T = 2 gives 0.84 at comb 0.58.
- Caveat: here the corpus-absent compositions are exactly the held-out class. In real data, "absent from the corpus" is a much larger set than "the right new idea". The tilt then spreads over many more candidates, and its benefit shrinks with the log of that set's size.

## 4. Newest runs (2026-11-26; `logs/battery_new.out`)

| run | within-filter recognition, 0.5k → 12k (chance) | gap reachable at 12k: top-p 0.95 / 0.99 / min-p 0.05 (0.5k values) | novelty tilt cov16k, T=1 → class tilt (cov1k) | need ratio |
|---|---|---|---|---|
| RW2L (11.6M) | 0.68 → 0.70 (0.24); filter 0.94 → 0.51 | 0 / 0 / 0 (0.75 / 1.00 / 0.72) | 0.26 → 0.76 (0.03 → 0.60) | 14× |
| RW2tr1 (triad, seed 1) | 0.74 → 0.81 (0.49); filter 0.87 → 0.70 | 0 / 0 / 0 (0.78 / 1.00 / 0.80) | 0.26 → 0.94 (0.035 → 0.62) | 10× |
| RW2Lr1 (11.6M, seed 1) | 0.58 → 0.57 (0.26); filter 0.91 → 0.62 | 0 / 0.05 / 0 (0.28 / 0.98 / 0.15) | 0.27 → 0.76 (0.03 → 0.60) | 32× |
| RW2Sr1 (0.9M, seed 1) | 0.65 → 0.62 (0.26); filter 0.94 → 0.57 | 0 / 0.08 / 0 (0.80 / 1.00 / 0.70) | 0.56 → 0.94 (0.12 → 0.84) | 14× |

The pattern is the same in every run: the wall is complete or nearly so by 12k, and the class tilt recovers much of the lost coverage (0.26–0.56 → 0.76–0.94 at N = 16384) at about 98–99% imitation retention.
