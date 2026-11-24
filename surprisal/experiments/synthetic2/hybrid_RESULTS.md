# Propose-early / execute-late hybrid: sampled check of the analytic prediction

Scripts: `hybrid_sample.py` (sampling), `hybrid_compare.py` (comparison with the analytic prediction).
Outputs: `results/hybrid_{RW2,RW2r1}_items.csv`, `results/hybrid_summary.csv`, logs in `logs/hybrid_*.out`.

## Method
- Items: the 40 gap items `w.test["gap"][:40]` that `evaluate2.py --max_items 40` uses. N = 1024 samples per item and method, T = 1, budget `max_new(w)`, exact verifier `w.verify`.
- (i) **late**: the step-12k checkpoint (`ckpt/RUN.pt`) samples from the query.
- (iii) **early**: the step-500 checkpoint (`ckpt/RUN_s500.pt`) samples from the query.
- (ii) **hybrid**: each sample from (iii) is cut after its DEF line (`DEF m o o [o] SEP`, up to the first SEP). If the sample does not start with DEF, it is cut after its first line instead (one reaction plus d mixture tokens). The cut is earlier if the sample hits EOS first. The 12k checkpoint then continues every prefix within the remaining budget.
- (ii) and (iii) share the same step-500 draws, so they are coupled per sample. Each is still an exact sample of its own procedure.
- **Analytic predictions** use the evaluate2 CSVs, following `../discovery_yield.py`:
  - late: `p_strat` of the 12k checkpoint;
  - early: `p_strat` of the step-500 checkpoint;
  - hybrid: `p_def_solving(500) × p_D_given_solving_def(12k)`.
- Predicted coverage = mean over items of 1 − (1 − p)^1024. Its sd treats p as exact and items as independent.

## Results (gap items, N = 1024)

| run | method | empirical mean success | empirical coverage (≥1 success) | analytic mean P(D\|q) | analytic coverage ± sd |
|---|---|---|---|---|---|
| RW2 | late (12k) | 0.00002 (1 / 40,960) | 0.025 | 0.00002 | 0.020 ± 0.021 |
| RW2 | **hybrid** | **0.0158** | **0.725** | 0.0165 | 0.782 ± 0.034 |
| RW2 | early (500) | 0.0086 | 0.850 | 0.0089 | 0.849 ± 0.035 |
| RW2r1 | late (12k) | 0 (0 / 40,960) | 0.000 | 0.00003 | 0.028 ± 0.022 |
| RW2r1 | **hybrid** | **0.0075** | **0.525** | 0.0062 | 0.574 ± 0.038 |
| RW2r1 | early (500) | 0.0041 | 0.775 | 0.0046 | 0.813 ± 0.037 |

Decomposition check for the hybrid (pooled over all draws):

| run | P_500(solving DEF): empirical / CSV | P_12k(D \| solving DEF drawn from 500): empirical / CSV canonical mean |
|---|---|---|
| RW2 | 0.0268 / 0.0271 | 0.591 / 0.540 |
| RW2r1 | 0.0193 / 0.0206 | 0.389 / 0.388 |

None of the hybrid's successes used a non-solving DEF.

## Agreement between analytic and empirical
- **Mean success matches well.**
  - RW2 hybrid: 0.0158 empirical vs 0.0165 analytic. Per-item correlation is 0.99, and only 1 of 40 items is more than 3 binomial sd off.
  - RW2r1 hybrid: 0.0075 vs 0.0062. Per-item correlation is 0.62, and 5 of 40 items are more than 3 sd off. The pooled rates agree, but the per-item analytic estimate is noisier here (see caveats).
  - Late and early: empirical and analytic agree in both runs.
- **Coverage is slightly lower than predicted for the hybrid**: 0.725 vs 0.78 (RW2) and 0.525 vs 0.57 (RW2r1), about 1.5 sd each. The likely cause is items whose analytic p is small but above zero, because the CSV's P(D | DEF) is estimated from only 64 forced samples per string. Such an item adds a fraction to predicted coverage but often gets zero successes in 1024 draws.
- **The 1-success vs 0-success difference for the 12k model is at the noise floor**, as predicted.

## Interpretation
- **The hybrid works as predicted.** Taking the DEF line from step 500 and executing with step 12k raises mean gap success by about 1000× over the 12k model (RW2: 0.00002 → 0.016) and gap coverage at N = 1024 from 0.03 to 0.73 (RW2), or from 0 to 0.53 (RW2r1).
- **The hybrid does not beat the step-500 model alone on coverage.**
  - Per item, the hybrid's mean success is about 2× the 500 model's, because the 12k model executes better. Its coverage is still lower: 0.73 vs 0.85 (RW2) and 0.53 vs 0.78 (RW2r1).
  - On 11 (RW2) and 18 (RW2r1) items, the 500 model drew solving DEFs but the 12k model never completed them (high over-budget rate: 0.47 / 0.55 of hybrid samples). Its execution after those DEFs is item-specific. The 500 model's own execution is weaker on average but covers more items.
  - The analytic table in `../discovery_yield.csv` shows the same ordering at N = 16,384. The step-500 model alone reaches 0.95 / 0.95, against 0.92 / 0.74 for the hybrid at 12k.
  - So "the hybrid recovers discovery yield" holds relative to the 12k model, but at these budgets it does not exceed the early checkpoint alone.

## Caveats
- The analytic hybrid formula multiplies the *total* solving-DEF mass of the 500 model by the *unweighted mean over canonical-order* solving strings of the 12k model's forced success. The exact value is Σ_strings P_500(string) P_12k(D | string), which is not stored in the CSVs.
  - This is harmless in pooled terms: in both runs the empirical P_12k(D | solving DEF drawn from 500) matches the canonical mean.
  - Per item it adds noise, and the all-orders mean is much lower in RW2r1 (0.19), so string mix matters per item. This, plus 64-sample estimates, explains the weaker per-item agreement in RW2r1.
- Hybrid and early samples share prefixes, so their difference is a paired comparison, not two independent ones.
- If a step-500 sample begins with a malformed DEF (no SEP within the line), the hybrid cut lands at the first SEP anywhere, or at EOS. Those samples fail the verifier regardless, so this choice does not affect success.
- Single seed (torch seed 0); N = 1024 only; 40 items per run.
