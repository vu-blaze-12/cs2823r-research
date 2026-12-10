# E2 on a pretrained LM: does imitation fine-tuning erase a pretrained model's ability to invent?

Design (pre-registered): [`notes/next_experiment_pretrained.md`](../../notes/next_experiment_pretrained.md).
From-scratch version: [`experiments/synthetic/RESULTS.md` §7](../synthetic/RESULTS.md).

**Rerun everything (resumable):** `bash experiments/pretrained/run_all.sh`

## Verdicts (pre-registered P1–P3 and falsifier)

| | prediction | verdict | key number (95% item-bootstrap CI, n = 30 gap items) |
|---|---|---|---|
| **P1** | step-0 invention bits lower than from scratch | **supported** | few-shot base model 7.2 bits vs XM3 (3.5M, same items) 11.0 bits at its first checkpoint (500 steps): paired −3.8 [−4.6, −2.9], lower on 29/30 items; −7.3 [−8.6, −6.0] vs XM3 at 1k |
| **P2** | invention bits rise with fine-tuning; exploitation stays or improves | **supported, non-monotone** | invention 0 → 1k: +7.4 [+4.8, +10.3], 29/30 rising; 50 → 1k: +4.9 [+2.7, +7.5]; within the edge-gated range 500 → 1k: +3.1 [+1.1, +5.5]. Exploitation improves: −2.2 [−2.9, −1.5] bits (0 → 1k). Step 200 is a transient outlier (below) |
| **P3** | exploitation at matched base accuracy better than from scratch | **supported at the one matched point; partial overall** | base S 2.82 (Qwen, 1k) vs 2.96 (XM3, 500): exploitation −1.0 [−1.8, −0.3] bits, P(D \| solving DEF) 0.073 vs 0.024. New-vs-known execution ratio 0.66 (gate ≥ 0.5 passes; no XM3 checkpoint ever passes, max 0.44). But absolute P(D \| solving DEF) at 1k (0.073) is no better than XM3's best (0.086–0.097) |
| **Falsifier** | invention bits *fall* with fine-tuning | **not triggered** on the pre-registered start-vs-end comparisons | all paired changes from 0, 50, 100 and 500 to 1k are positive with CIs excluding 0; per-item Spearman(inv, log step) over fine-tuned checkpoints +0.42 [+0.28, +0.55]. The only fall is 200 → 500, a recovery from the step-200 collapse |

**Bottom line.** A pretrained prior starts much closer to inventing a new definition than a from-scratch imitator
(about 7 bits, nearly uniform over the 36 compositions). Imitation fine-tuning removes that advantage fast: by
1k steps (32k sequences, the data XM3 saw in 125 steps) invention bits are back at the from-scratch level
(14.6 vs 14.5 for XM3 at 1k steps), and the last doubling (500 → 1k) adds +3.1 [+1.1, +5.5] bits, like XM3's ≈ 3 bits per doubling. This is the horizon on
a real pretrained architecture. Exploitation improves over the same range (XM3's is flat after 1k), so total gap distance rises
less (+5.2 [+2.4, +8.2] bits, 0 → 1k; 500 → 1k: +1.9 [−0.4, +4.6], n.s.).

## Results

![fig](figures/fig_E2_pretrained.png)

`figures/fig_E2_pretrained.png`. Left: gap-item distance and its split, combinational distances, and (dotted) XM3's
invention bits against *its own* training steps (batch 256, so XM3 has seen 8× more sequences at equal step).
Step 0 is the base model with a few-shot prompt. Right: per-query KL(P_*‖P_M); edge-fact accuracy on top.
Tables: `results/E2_pretrained_Q05.csv`, tests: `results/E2_pretrained_Q05_tests.json`, items: `results/Q05_s*_items.csv`.

| step | edge-fact acc | base S | macro S | invention bits (mean [CI]; median) | ... given some DEF | exploitation bits | gap S | P(D \| solving DEF) | P(D \| known DEF), macro items | P(any DEF), gap q | KL gap / macro / base |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 (few-shot) | 0.00 | 9.0 (floor) | 9.0 (floor) | 7.2 [6.2, 8.2]; 7.8 | 6.0 | 7.0 (all censored) | 14.2 | 0.000 | 0.000 | 0.43 | 93 / 83 / 52 |
| 50 | 0.38 | 8.9 | 9.0 | 9.7 [8.8, 10.6]; 9.0 | 9.1 | 7.0 | 16.6 | 0.001 | 0.000 | 0.70 | 35 / 22 / 15 |
| 100 | 0.87 | 7.8 | 9.0 | 11.2 [10.2, 12.3]; 11.1 | 10.3 | 6.9 | 18.2 | 0.002 | 0.005 | 0.52 | 17 / 14 / 9 |
| 200 | 0.97 | 6.2 | 9.0 | **41.2** [39.0, 43.7]; 41.0 | 15.1 | 6.8 | 48.1 | 0.004 | 0.007 | **0.000** | 44 / 40 / 7 |
| 500 | 0.96 | 4.1 | 8.4 | 11.5 [10.3, 12.9]; 10.6 | 10.1 | 6.0 | 17.4 | 0.023 | 0.042 | 0.40 | 16 / 11 / 5 |
| 1000 | 1.00 | 2.8 | 7.5 | 14.6 [12.0, 17.8]; 11.7 | 13.6 | 4.8 | 19.4 | 0.073 | 0.111 | 0.52 | 20 / 9 / 4 |

Edge-fact accuracy passes the ≥ 0.95 gate from step 200 on. Steps 50 and 100 are reported but fail the gate,
so their exploitation numbers measure "does not know the graph yet"; their invention bits are still exact.

**Findings.**
1. **The pretrained prior has invention mass, and it is undirected.** At step 0 the model writes *some* DEF line
   on 43% of queries (base, macro and gap alike), and among DEF lines it does not prefer known concepts
   (P(new)/P(known) = 1.00). Invention bits (7.2) are close to the "uniform over DEF lines" value
   (−log2(0.43 · 4/144) ≈ 6.4 bits for a single solving concept). So P1 holds because the prior is broad, not
   because it knows which composition to define. It cannot exploit (it does not know the graph), so S is
   dominated by censored exploitation at step 0.
2. **Fine-tuning concentrates DEF mass on the corpus's concepts within 50 steps.** P(new)/P(known) on gap
   queries drops 1.00 → 0.04 (50) → 0.02 (100, 500) → 0.01 (1k). The conditional invention bits (given that a DEF
   is written) rise 6.0 → 9.1 → 10.3 → 10.1 → 13.6, i.e. +7.7 [+5.2, +10.6] with 30/30 items rising from 0 to 1k.
   Unhinted samples on gap items never succeed (2 successes in 19,200 fine-tuned samples, both at 500).
3. **Step 200 is a transient collapse of DEF writing.** At step 200, P(any DEF) ≈ 0 on every query type
   (training loss spiked at step 200: 0.399 → 0.445), so invention bits jump to 41 and KL on macro queries to 40 bits.
   By step 500 DEF writing has recovered (0.40). This is the one place invention bits fall (200 → 500), and it is
   a recovery, not invention. Even conditional on writing a DEF, invention is non-monotone (15.1 → 10.1 → 13.6).
4. **The model never conditions DEF-writing on the query.** P(any DEF) is the same on base, macro and gap
   queries at every checkpoint (e.g. 0.46 / 0.48 / 0.52 at 1k), although P_* writes a DEF only when base distance
   exceeds the budget. At 1k steps the model has learned the *marginal* DEF rate, not when a concept is needed.
5. **Exploitation and the gate.** With a solving new DEF forced, success rises 0.000 → 0.073 (1k); with the corpus
   process's own known DEF forced on macro items, 0.111. The ratio (0.56–0.66 from step 200 on) passes the
   pre-registered ≥ 0.5 gate, which XM3 never passed (0.32 at 500, 0.44 at 1k, 0.11–0.24 later). So relative to
   using known definitions, the pretrained model uses new ones almost as well: the "exploitation gap" of the
   from-scratch models is at least partly a from-scratch artefact. The absolute level is still low because
   planning is weak overall at 1k steps (base items: 23% of samples succeed, like XM3 at 500 steps with 19%; XM3 reached 60% by 1k of its steps). Failure mix
   with a forced solving DEF at 1k: 69% invalid edge, 13% over budget, 10% malformed (XM3: mostly over budget).
   7/30 items remain censored.
6. **Placebo definitions never help:** 0 successes in 5,760 forced placebo samples at every checkpoint
   (0/34,560 in total).
7. **Imitation is query-relative again.** From 500 to 1k, KL(P_*‖P_M) falls on base (−1.1 [−2.2, −0.1]) and macro
   queries (−1.8 [−3.2, −0.6]) but rises on gap queries (+3.7 [+1.1, +6.6]), as in XM3 (whose gap KL is U-shaped
   with its minimum at 2k). The gap lemma is vacuous here too (KL ≥ 16 bits).


## Setup

**World.** Exactly the XM3 world: `MacroWorld(MacroConfig(seed=0, n_known=18, full_explicit=True))` from
`experiments/synthetic/macro.py`, imported unchanged. n = 200 nodes, out-degree 3, R = 6 relations, step budget
K = 4, 36 concepts (18 used by P_*, 18 never used), same corpus pairs, same held-out items. We evaluate the
first 30 items of each type, which are the same 30 gap items as in the XM3 analysis, so comparisons with the
from-scratch model are paired by item.

**Text rendering** (`textworld.py`). World tokens are rendered as text; generated text is parsed back to world
tokens and checked by the unchanged `MacroWorld.mverify`.

```
Task: from Adam to Rebecca in at most 4 steps.
Define gamma as: take the doctor, then the neighbor.
Path: Adam, gamma: doctor Steve then neighbor Stan, neighbor Sheila, parent Jon, gamma: doctor Sean then neighbor Rebecca.
```

- Nodes: 200 English first names. Relations: parent, employer, friend, teacher, neighbor, doctor. Macro symbols:
  alpha, beta, gamma, delta. Each is exactly one Qwen2.5 token with its leading space; all 210 ids are distinct.
- A DEF line is `Define {m} as: take the {r_x}, then the {r_y}.\n`; a base step `, {r} {Y}`; a macro step
  `, {m}: {r_x} {Z} then {r_y} {Y}` (the `full_explicit` format); the trace ends with `.\n`.
- Self-test (`python textworld.py`): render→parse round trip 1.000 on 3,000 corpus traces and on every P_*
  support trace of the evaluated items; in context, every name/relation/symbol is exactly one token and the
  query/trace token boundary is stable (1.000); the 144 DEF lines are distinct and prefix-free.
- Edge facts: `Fact: the {r} of {u} is {v}.\n`. Edge-fact accuracy = greedy top-1 on the target name over all
  600 edges.

**Model and training** (`train.py`). Qwen2.5-0.5B base (HF `Qwen/Qwen2.5-0.5B`), full fine-tune, fp32 master
weights with bf16 autocast, AdamW (lr 1e-4, betas 0.9/0.98, wd 0.1, 20 warm-up steps then constant, clip 1.0),
batch 32 (2 micro-batches, gradient checkpointing), planned 2,000 steps, stopped at ≈1,200 by an OOM (see Caveats). Data exactly as `MacroSampler`: 20% edge facts,
80% a uniformly drawn corpus pair with a fresh P_* derivation; loss on the trace only. Checkpoints (bf16) at
50, 100, 200, 500, 1000. Step 0 is the untuned base model with an 8-example few-shot prompt of corpus
derivations (4 base, 4 macro with DEF lines of known concepts; `results/Q05_s0_fs_fewshot_prompt.txt`).

**Measurement** (`evaluate.py`, following `evaluate_macro.py`; `analyze.py` following `analyze_e2_horizon.py`).
- Invention bits `−log2 P_M(DEF line of a solving concept | q)`, summed over the 4 symbols, exact by teacher
  forcing (fp32) of the canonical tokenisation.
- Exploitation `P(D | solving DEF forced)`: 32 samples per (solving concept, symbol) = 128 per concept
  (≥ 64 per concept as required); censored floor 0.5/64 as in the synthetic analysis. `S = inv + exp`.
- Placebo: 3 random never-used, non-solving concepts per gap item, 64 samples each.
- Base and macro distance: N = 256 samples per item, `−log2 max(succ/N, 0.5/N)`.
- Macro execution check: `P(D | P_*'s own DEF forced)`, 16 samples per (concept, symbol).
- KL(P_*‖P_M | q): exact over P_*'s support, teacher forcing.
- Sampling at T = 1 in bf16; 95% CIs by item bootstrap (paired across checkpoints and, for P1/P3, against the
  from-scratch XM3 model on the same items).

## Caveats

- **Training stopped at 1k steps, not 2k.** The run hit an MPS out-of-memory error at step ≈ 1,200 (backward pass on
  a long batch at the 12.8 GB cap). The resume checkpoint had been deleted to save disk, and on the coordinator's
  instruction we did not retrain. Steps 0–1k cover the pre-registered test; the 2k point is missing, so we cannot say
  whether exploitation keeps improving or saturates (XM3 saturates at ≈ 0.09). `run_all.sh` now trains to 1k.
- **One seed, one world, one model, 30 items.** CIs are item-bootstrap only; no seed variance. The step-200 collapse
  shows how noisy single checkpoints of a full fine-tune at lr 1e-4 can be; a second seed or a lower lr would tell
  whether it is typical.
- **Step 0 differs in prompting.** Step 0 uses an 8-example few-shot prompt; fine-tuned checkpoints are queried
  zero-shot, as the synthetic models are. P1 compares the prompted base model with XM3's *first saved checkpoint*
  (500 steps), not with a randomly initialised model (which would be near-uniform, ≈ 6–8 bits too).
- **Steps are not comparable across runs.** Qwen uses batch 32 and XM3 batch 256. Per sequence seen, the Qwen
  model learns much faster; per step, its invention bits at 1k (14.6) equal XM3's at 1k (14.5). The "matched base
  accuracy" comparison for P3 has a single matched pair (Qwen 1k vs XM3 500).
- **Downsizing relative to `evaluate_macro.py`.** N = 256 (base, macro) and 128 (gap) unhinted samples instead of
  512; 32 forced samples per (solving concept, symbol) (128 per concept) instead of 64; 16 per (concept, symbol)
  for the macro execution check. The censoring floor 0.5/64 is kept, so exploitation bits are comparable but slightly
  noisier; base/macro floors are 0.5/256 (9.0 bits) instead of 0.5/512.
- **Canonical tokenisation only.** Teacher-forced probabilities (invention bits, KL) are for the canonical
  tokenisation of each DEF line or trace, a lower bound on the string probability. Sampled outputs are parsed as
  text, so non-canonical tokenisations can still succeed. Sampling ran in bf16 and teacher forcing in fp32 from bf16
  checkpoints.
- **The text world carries semantics the token world lacks.** "parent", "employer" etc. are real words with a random
  graph behind them; the prior's expectations (e.g. about grandparents) are wrong here, which could help or hurt.
- Evaluation wall-clock times in `logs/eval_s*.out` include long pauses from the machine sleeping on battery; this
  does not affect the numbers.

## Surprises

1. **Within 50 fine-tuning steps the prior's preference over definitions flips** from uniform to 25:1 for corpus
   concepts. The horizon on a pretrained model is fast, not slow.
2. **A transient global collapse of DEF writing at step 200** (P ≈ 0 for every query), followed by recovery. If one
   had only that checkpoint, invention would look 30 bits worse.
3. **New definitions are executed nearly as well as known ones (ratio 0.66)**, unlike every from-scratch run, but the
   failures are now mostly *invalid edges* rather than over-budget plans. Edge-fact accuracy (0.997) overstates how
   reliably the model uses the graph inside a derivation.
4. **The model does not learn when to define**: P(any DEF) is identical across item types at every checkpoint.

## Files

- `textworld.py`: rendering, parser, few-shot prompt, tokenisation self-test (imports `experiments/synthetic/macro.py`).
- `lm.py`: shared-prefix KV-cache sampler and exact teacher forcing for Qwen on MPS.
- `train.py`: full fine-tune (logs `logs/Q05_train.jsonl`, checkpoints `ckpt/Q05_s*.pt`, git-ignored).
- `evaluate.py`: one checkpoint → `results/Q05_s{step}[_fs]_items.csv` (resumable per item).
- `analyze.py`: tables, paired tests, P1/P3 comparisons with XM3, figure.
- `run_all.sh`: the whole pipeline.
