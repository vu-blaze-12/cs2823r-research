# Discovery distance: how imitation training moves models away from ideas absent from their data

*Aaron Li and Viraj Singh. Supervised by Zi Wang. Harvard CS 2823r.*
Paper draft: [`paper/main.pdf`](paper/main.pdf). Original proposal: [`2823r-surprisal.pdf`](2823r-surprisal.pdf).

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
   - **Suppression.** Training mostly stops the model proposing new definitions at all, and erodes the recognition signal.
   - **Net effect.** Over training, distance to these "snapshot-gap" discoveries rises +10.9 bits [+8.8, +13.2] (39/40 items; replicate +7.6). Discoveries that recombine known parts fall to 0.01 bits.
   - **Preliminary.** More inferable ideas are both recognised more (ρ ≈ 0.6) and eroded more (ρ = 0.30 [0.08, 0.50]).
2. **Discovery under search collapses as imitation improves** ([`experiments/discovery_yield.py`](experiments/discovery_yield.py)).
   - The share of gap problems a best-of-16,384 search with a perfect verifier would solve falls 0.95 → 0.2 (reaction world), and 0.25–0.41 → ≤ 0.06 (graph world, 4 runs).
   - **The best checkpoint for discovery is an early one, not the best imitator.**
   - Proposing the idea with an early checkpoint and executing with a late one gives at least 100× the final model's per-sample success (verified by sampling). It does not beat the early checkpoint alone on coverage.
3. **The recession is what any rational imitator does.**
   - A Bayesian or counting imitator recedes from a never-taken move at exactly *j* bits per doubling of data, where *j* is the number of context levels at which the move is unseen (Prop. 13). An order-*n* counter recedes at *n*−1 bits per doubling.
   - The transformers recede at 3–6 bits per doubling, inside that rational range but from far closer: they generalise first, then forget.
   - An earlier claim of an interpolation-specific acceleration was not supported once counter order was swept, and it is withdrawn.
4. **A second world agrees, with a harder twist** (graph-navigation world; [`experiments/synthetic/`](experiments/synthetic/)).
   - Gap distance rises +10.6 to +13.7 bits across 5 runs: 2 worlds, 2 sizes, 2 weight decays.
   - Here the model also cannot *use* new definitions (exploitation gap), so for imitators the "conceptual gap" class collapses into "out of reach".
5. **Real models with known training data** (Pythia × findings verified absent from the Pile via infini-gram; pre-registered; [`experiments/pythia/`](experiments/pythia/)).
   - Findings in the data get closer with training (−7.2 bits [−10.6, −4.3]) and with scale (−1.6 bits per doubling of parameters).
   - 2021–2025 findings that are absent from the data stay at a constant, below-chance distance across 143× more training and 17× more parameters.
   - The seen/unseen gap widens.

## Theory (see [`notes/theorems.md`](notes/theorems.md) and [`notes/theory.md`](notes/theory.md))

- **Hint value and Lemma A.** Hint value is pointwise mutual information (known; cf. Pass 2026). Lemma A adds that a hint worth *V* bits certifies that every equally useful route costs the model at least *V* bits.
- **Rational horizon (Prop. 13) and gap lemma.** Any consistent imitator must recede from moves its snapshot never makes. A Bayesian does so at a data-determined rate.
- **Max-margin closure (Thms. 8, 11).** Under interpolating gradient descent on log-linear policies, the distance to every discovery that must leave the closure diverges as Θ(log t).
  - In the theorem's own model class on the graph world's concept task, the closure excludes exactly the 30 gap items and none of the 60 others.
  - It does not predict the transformers' rate or item ranking.
- **Search with checkers (Thms. 1–3).** Exact optimum and minimax bounds. A checkable hint is worth only log(1 + 2^(a−b)) bits of compute.

## Limitations

- Small models: ≤ 12M parameters from scratch, a 0.5B fine-tune, and Pythia ≤ 2.8B.
- 2–4 seeds per world.
- The theorem explains which class of discoveries recedes, not the transformers' rate.
- Real-model evidence shows that absent findings are not approached; it does not show a recession.

## Repository map

| Path | What it holds |
|---|---|
| `paper/` | LaTeX source and PDF (NeurIPS 2025 style) |
| `notes/theorems.md`, `notes/theory.md` | Proofs and theory notes |
| `notes/related_work.md` | Verified related work |
| `experiments/synthetic2/` | Reaction world (centrepiece): `RESULTS.md`, `hybrid_RESULTS.md` |
| `experiments/synthetic/` | Graph world, controls, counting baselines (`ngram_order.py`) |
| `experiments/discovery_yield.py` | Search-yield analysis across both worlds |
| `experiments/pythia/` | Known-data cutoff study: `PREREG.md`, `RESULTS.md` |
| `experiments/theory/` | Numerical checks of the theorems; concept-world log-linear model |
| `experiments/pretrained/` | Qwen2.5-0.5B fine-tuned on the graph world |
| `experiments/chrono/`, `experiments/countdown/` | Supporting validation: yearly-cutoff ChronoGPT; hint measurements on Qwen |
| `gpulock.py` | GPU-slot lock used for all runs on one Apple-silicon laptop |

**Reproducing.** Each experiment directory has a `RESULTS.md` with the exact commands. Model checkpoints and raw sample dumps are not committed; they are regenerated by the run scripts. All runs used one Apple M5 (24 GB). Use Python 3.11 with torch (MPS), mlx-lm, transformers, numpy, scipy, pandas and matplotlib.
