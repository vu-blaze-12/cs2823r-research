# Discovery distance: how imitation training moves models away from ideas absent from their data

*Aaron Li and Viraj Singh. Supervised by Zi Wang. Harvard CS 2823r.*
Paper draft: [`paper/main.pdf`](paper/main.pdf); full write-up: [`paper/full_writeup.pdf`](paper/full_writeup.pdf); [executive summary](EXECUTIVE_SUMMARY.md). Original proposal: [`2823r-surprisal.pdf`](2823r-surprisal.pdf).

## Idea

Benchmarks for AI-driven science report whether a model reaches a discovery, not how far away it was. We measure the **distance** from a model to a verifier-defined discovery `D` as the bits it is missing, `S(D|q) = −log2 P(D|q)`, and we use hints to locate where those bits sit.

We then ask what imitation training (next-token prediction on a fixed snapshot of knowledge) does to that distance:
- for discoveries the snapshot already contains;
- for discoveries that recombine what it contains;
- for discoveries that need an idea the snapshot never uses.

## Main results

1. **Models recognise the right unused idea, and imitation training suppresses it** (synthetic "reaction world", where the snapshot process is known exactly; [`experiments/synthetic2/`](experiments/synthetic2/)).
   - **Recognition.** Early in training, when the model writes a never-used definition, it picks the one that solves the problem with probability 0.64, against a 0.04 chance level.
   - **Execution works.** Given the right definition, the model uses it about as well as a known one: success ratio 0.88 at 1k steps.
   - **Suppression.** Training mostly stops the model proposing new definitions at all (+6.4 bits [+3.8, +9.0], 4 seeds). Recognition largely survives: the solving share of new-definition mass stays at 0.3–0.5, against 0.04 chance. Its erosion is seed-dependent.
   - **Net effect.** Over training, distance to these "snapshot-gap" discoveries rises by +10.9, +7.6, +7.5 and +8.2 bits across 4 seeds (39/40 items each). Discoveries that recombine known parts fall to 0.01 bits.
   - **Replications.** A second held-out structural class (triads) rises +8.2 bits [+7.0, +9.4] (40/40), entirely through proposal. A 0.9M-parameter model rises +6.1 bits (35/40).
   - **Inferability** (pre-registered, 4 seeds): ideas more strongly implied by the corpus are recognised more (ρ = 0.62 [0.45, 0.72]). Neither erosion (ρ = 0.08 [−0.10, 0.24]) nor suppression depends on inferability. Absence is charged to the class as a whole (Prop. 14). An earlier 2-run estimate (ρ = 0.30) did not replicate.
2. **Discovery under search collapses as imitation improves** ([`experiments/discovery_yield.py`](experiments/discovery_yield.py)).
   - The share of gap problems a best-of-16,384 search with a perfect verifier would solve falls 0.95 → 0.2 (reaction world), and 0.25–0.41 → ≤ 0.06 (graph world, 4 runs).
   - **The best checkpoint for discovery is an early one, not the best imitator.**
   - **One scalar recovers most of it (novelty-tilted decoding).**
     - Up-weighting the first line's corpus-absent definitions by 2^β, with β chosen on ordinary items only and keeping 98% of their success, raises final-model gap coverage (N = 16k) from 0.21/0.19/0.53/0.44 to 0.78/0.73/0.94/0.92 across 4 seeds.
     - If every corpus-absent string is tilted, not just the right class, coverage reaches 0.63/0.64/0.84/0.78.
     - The closed form is verified by sampling. Temperature is a much worse knob (Pareto-dominated).
     - See [`DECODING.md`](experiments/synthetic2/DECODING.md) and `figures/fig_tradeoff.png`.
   - **Truncated decoding makes the gap a wall.**
     - Under nucleus sampling (top-p 0.99), the share of gap discoveries that remain reachable at all falls from 1.00 to 0.00–0.08 across 4 seeds; under min-p 0.05 it falls to 0.
     - Every recombination stays reachable.
     - The same happens on a pretrained Qwen2.5-0.5B fine-tuned on the graph world: under top-p 0.95, reachable gap items fall 1.00 → 0.40 → 0.10 → 0.03 at steps 0/50/100/1000, while recombinations stay at ≥ 0.97. The exception is step 200, a known transient where the model briefly stops writing definitions and nothing is reachable.
     - Temperature only rescales the recession rate by 1/T (Cor. 13.1; [`experiments/synthetic2/DECODING.md`](experiments/synthetic2/DECODING.md)).
   - Proposing the idea with an early checkpoint and executing with a late one gives at least 100× the final model's per-sample success (verified by sampling). It does not beat the early checkpoint alone on coverage.
3. **The recession is what any rational imitator does.**
   - A Bayesian or counting imitator recedes from a never-taken move at exactly *j* bits per doubling of data, where *j* is the number of context levels at which the move is unseen (Prop. 13). An order-*n* counter recedes at *n*−1 bits per doubling.
   - The transformers recede at 3–6 bits per doubling, inside that rational range but from far closer: they generalise first, then forget.
   - An earlier claim of an interpolation-specific acceleration was not supported once counter order was swept, and it is withdrawn.
   - **The optimiser sets the horizon's shape** (pre-registered, [`WD_PREREG.md`](experiments/synthetic2/WD_PREREG.md)). At constant learning rate with no weight decay, proposal suppression keeps rising at +2.3 bits per doubling [+1.3, +3.4]. With weight decay 0.1 it plateaus near 13 bits (+0.04 [−0.40, +0.52] over 12k–48k). This matches Prop. 14(e): unregularised imitators recede without bound, and regularised ones saturate.
4. **A second world agrees, with a harder twist** (graph-navigation world; [`experiments/synthetic/`](experiments/synthetic/)).
   - Gap distance rises +10.6 to +13.7 bits across 5 runs: 2 worlds, 2 sizes, 2 weight decays.
   - Here the model also cannot *use* new definitions (exploitation gap), so for imitators the "conceptual gap" class collapses into "out of reach".
5. **A pretrained LM shows the same pattern** (Qwen2.5-0.5B fine-tuned on the reaction world; pre-registered; 2 seeds; [`experiments/pretrained2/RESULTS.md`](experiments/pretrained2/RESULTS.md)). All four pre-registered predictions are supported (Holm):
   - P1 proposal suppression: +5.7 bits [+4.4, +7.0].
   - P2 recognition: +0.46 above chance.
   - P3 truncation wall: gap reachability falls by 0.87, comb stays reachable.
   - P4 novelty tilt: +0.32 coverage; +0.21–0.22 label-free.
   - Discovery coverage peaks at step 500 and collapses by step 2000 in both seeds.
   - Three more non-pre-registered seeds (one partial) agree in direction. The label-free rescue is about +0.21 at N = 1024 in four of five seeds (+0.06 in the one with the deepest collapse).
6. **Real models with known training data** (kept in the repo, dropped from the current paper draft; Pythia × findings with zero count in context in the Pile via infini-gram; pre-registered; [`experiments/pythia/`](experiments/pythia/)).
   - Findings in the data get closer with training (−7.2 bits [−10.6, −4.3]) and with scale (−1.6 bits per doubling of parameters).
   - 2021–2025 findings absent from the data come closer more slowly on summed surprisal. For combinational findings the late-training change is −0.53 bits [−0.89, −0.18], roughly half the seen rate; concept-requiring findings show no significant change.
   - Models never come to prefer the true absent finding over matched distractors: P(true | set) stays at 0.10–0.17, against 0.20 chance, across 143× more training and 17× more parameters.
   - The seen/unseen gap widens.
7. **A corpus that keeps inventing** (pre-registered, with five pre-registered addenda; toy transformers and Qwen2.5 0.5B/1.5B/3B/7B; [`experiments/invention/RESULTS.md`](experiments/invention/RESULTS.md)). 28 of 120 concepts debut during training.
   - Toy (T1–T3 all supported, all replicate at a second model seed): cohorts still recede before their debut (+1.18 bits per doubling [+1.00, +1.36]); the held-out class still recedes, less (+1.10 [+0.39, +1.82] from 1k to 12k); variety protects it beyond a trigram (−2.80 bits [−3.56, −2.05]).
   - The protection comes from variety, not arrival: using the same concepts from step 0 protects equally, and doubling the invention rate adds nothing.
   - Qwen: protection (L2, −2.9 to −5.2 bits) and held-out recession (L3) at every size from 0.5B to 7B (7B: one seed per arm); pre-debut recession (L1) not supported at any size, although the same concepts recede in a never-inventing corpus. Static variety protects at least as much as arrival (C1, C2).

## Theory (see [`notes/theorems.md`](notes/theorems.md) and [`notes/theory.md`](notes/theory.md))

- **Hint value and Lemma A.** Hint value is pointwise mutual information (known; cf. Pass 2026). Lemma A adds that a hint worth *V* bits certifies that every equally useful route costs the model at least *V* bits.
- **Rational horizon (Prop. 13) and gap lemma.** Any consistent imitator must recede from moves its snapshot never makes. A Bayesian does so at a data-determined rate.
- **Decoding (Cor. 13.1).** Temperature T divides the recession rate by about T, at a constant imitation cost. Truncated decoding (top-p, top-k, min-p) assigns exactly zero at finite training.
- **Suppression without forgetting (Prop. 14).** In a factorised log-linear policy, recognition among new ideas is independent of the class offset. The offset falls at log t, so the proposal term recedes while recognition converges.
- **Max-margin closure (Thms. 8, 11).** Under interpolating gradient descent on log-linear policies, the distance to every discovery that must leave the closure diverges as Θ(log t).
  - In the theorem's own model class on the graph world's concept task, the closure excludes exactly the 30 gap items and none of the 60 others.
  - It does not predict the transformers' rate or item ranking.
- **Search with checkers (Thms. 1–3).** Exact optimum and minimax bounds. A checkable hint is worth only log(1 + 2^(a−b)) bits of compute.

## What did not hold up

Each of these was tested and is reported in the paper.
- **Withdrawn: "interpolation-specific acceleration".** Transformers recede faster than rational counters only if counter order is fixed at 3. Once order is swept, they are inside the rational range.
- **Did not replicate: "more inferable ideas erode more".** ρ = 0.30 on 2 runs became 0.08 [−0.10, 0.24] on 4.
- **Artefact: "recognition erodes".** It came from a chance level that ignored direction. Within-filter selection holds through the main runs. It erodes only slowly where suppression keeps growing (constant LR, no weight decay).
- **Withdrawn: a model-size trend.** The ordering reverses between seeds.
- **Replaced: "temperature slows recession by exactly 1/T".** The exact identity adds a Rényi-entropy term, and measured ratios are below 1/T.
- **Failed, Pythia: the pre-registered late-recession prediction.** Absent findings do not recede. On summed surprisal, combinational ones approach slowly; on preference over distractors, none improves.
- **Recorded, interim seed 0 of the pretrained arm: Q3 was "not supported"** (its comb control was 0.933 vs 0.95). On two seeds, the pre-registered test is met exactly at threshold.

## Limitations

- Small models: ≤ 12M parameters from scratch, a 0.5B fine-tune, and Pythia ≤ 2.8B.
- Reaction world: 4 seeds on the pair class, 1 on the triad class, 1 at 0.9M parameters.
- Graph world: 2–4 runs.
- The novelty tilt is shown where "corpus-absent" is a small set. In real corpora it is vast, so the gain will be diluted.
- The theorem explains which class of discoveries recedes, not the transformers' rate.
- Real-model evidence shows that absent findings are approached more slowly than seen ones and never preferred over distractors; it does not show a recession.

## Repository map

| Path | What it holds |
|---|---|
| `paper/` | NeurIPS submission (`main.tex`, 9-page main text) and the full long-form write-up (`full_writeup.tex`, generated by `make_full_writeup.py`) |
| `EXECUTIVE_SUMMARY.md` | 3-page executive summary |
| `CLEANUP.md` | What was archived or deleted, and how to regenerate it |
| `notes/theorems.md`, `notes/theory.md` | Proofs and theory notes |
| `notes/related_work.md` | Verified related work |
| `experiments/synthetic2/` | Reaction world (centrepiece): `RESULTS.md`, `hybrid_RESULTS.md` |
| `experiments/synthetic/` | Graph world, controls, counting baselines (`ngram_order.py`) |
| `experiments/discovery_yield.py` | Search-yield analysis across both worlds |
| `experiments/pythia/` | Known-data cutoff study: `PREREG.md`, `RESULTS.md` |
| `experiments/invention/` | Corpus that keeps inventing (toy + Qwen ladder, run on C3): `PREREG.md`, `RESULTS.md`, `RESULTS_TOY.md`; raw CSVs packed in `data/` (`data/unpack.sh`) |
| `experiments/theory/` | Numerical checks of the theorems; concept-world log-linear model |
| `experiments/pretrained/` | Qwen2.5-0.5B fine-tuned on the graph world |
| `experiments/chrono/`, `experiments/countdown/` | Supporting validation: yearly-cutoff ChronoGPT; hint measurements on Qwen |
| `gpulock.py` | GPU-slot lock used for all runs on one Apple-silicon laptop |

**What is not in the repository.**
- Model checkpoints and raw per-sample dumps.
- The pretrained arm's resumable `*.jsonl` evaluation files; the `*_items.csv` files the analyses read are included.
- The n-gram per-concept `*_pc.npz` files; regenerate them with `experiments/synthetic2/ngram_sweep2.py`.
- Pythia's quarantined invalid outputs; see `experiments/pythia/RESULTS.md`.
- Internal working notes: LOG, review rounds, revision notes.

Every reported number is computed from files that are included. The analysis logs that documents cite as sources (e.g. `experiments/synthetic2/logs/analyze_v3.out`, `experiments/pretrained2/logs/analyze.out`) are included.

**Reproducing.** Each experiment directory has a `RESULTS.md` with the exact commands. Model checkpoints and raw sample dumps are not committed; they are regenerated by the run scripts. All runs used one Apple M5 (24 GB). Use Python 3.11 with torch (MPS), mlx-lm, transformers, numpy, scipy, pandas and matplotlib.
