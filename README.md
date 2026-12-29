# Discovery Distance

**Imitation Training Moves Models Away from Ideas Absent from Their Data**

Aaron Li and Viraj Singh. Advisor: Zi Wang. Harvard CS 2823R, Fall 2026.

[**Paper (PDF)**](paper/discovery_distance.pdf) · [Original code release](https://github.com/aaronli28/Discovery-Distance) · [Measurements](measurements/)

Benchmarks for AI-driven research report *whether* a model reaches a discovery, not *how far away* it was. We measure that distance in bits,

$$S_M(D \mid q) = -\log_2 P_M(D \mid q),$$

the negative log-probability that a model's sampling process produces a verifier-accepted solution $D$ to question $q$. Each extra bit doubles the budget a best-of-$N$ search needs. We then ask what imitation training does to discoveries that need a **shortcut**: a new technique, built from familiar moves, that the training data never use.

## Main findings

- **Models stop proposing new shortcuts, but still recognize the right one.** In a synthetic world where we know exactly what the data contain, distance to these discoveries rises by 7.5 to 10.9 bits during training. Most of the rise is in proposing any new shortcut at all. Recombining known shortcuts becomes nearly free.
- **Search gets worse as imitation improves.** The share of these questions solved by best-of-16,384 search falls from 0.87–0.98 early in training to 0.19–0.53 at the end.
- **Pretrained models do the same.** Fine-tuning Qwen2.5 (0.5B, 1.5B, 3B) on this world raises proposal cost by 5 to 8 bits.
- **Variety in the data helps, but doesn't stop it.** A corpus that keeps introducing new shortcuts ends about 3 to 5 bits closer. Using the same shortcuts from the start helps about as much in the small models.

![Figure 1: proposing a new shortcut gets more expensive while choosing the right one stays below chance](paper/figures/figure1.png)
*Figure 1. Reaction world. Proposal bits (orange) rise with training while selection bits (blue) stay below picking at random among the new shortcuts.*

![Figure 2: a corpus that keeps introducing shortcuts slows the recession](paper/figures/figure2.png)
*Figure 2. Bits to propose a never-used shortcut, by training corpus. Lower is closer.*

## Check the numbers yourself

This recomputes the paper's statistics and figures from the saved measurements. It takes about a minute on a CPU.

```bash
git clone --depth 1 https://github.com/vu-blaze-12/cs2823r-research.git && cd cs2823r-research
python -m venv .venv && source .venv/bin/activate
pip install -e ".[test]"
bash scripts/from_measurements.sh
```

The raw outputs for Qwen2.5-1.5B and 3B in Table 1 are not included. See [`measurements/README.md`](measurements/README.md) for what is there and how it was prepared.

## Repository layout

```
discovery_distance/
  common/        transformer, sampling and teacher forcing, the shared training loop, statistics, paths
  reaction/      Experiment 1: the reaction world, with transformers trained from scratch (Section 4, App. B)
  invention/     Experiment 2: the inventing corpus, toy models (Section 5, App. D)
  qwen/          Qwen2.5 fine-tuned on the reaction world (Table 1) and the inventing corpus (Figure 2, App. D)
  graph/         the graph world (App. C), including its Qwen2.5-0.5B arm (graph/qwen/)
  paper_figures.py   draws every figure of the paper from the measurements
scripts/         run recipes reproducing every reported run (reaction.sh, invention.sh, graph.sh, qwen_*.sh)
prereg/          the pre-registrations, verbatim
measurements/    per-question outputs of the paper's runs
paper/           the paper and its figures
tests/           fast tests of the worlds, verifiers, samplers and statistics
```

| Paper | Code |
|---|---|
| Distance, Prop. 2 (distance is compute), coverage | `common/stats.py` (`surprisal_ci`, `log2_budget_half`, `coverage`) |
| Shortcuts, base / comb / gap questions, P_*, verifier | `reaction/world.py`, `graph/world.py` |
| Eq. (1): proposal, direction, choice, execution | `reaction/evaluate.py` (exact first-line masses, stratified distance), `reaction/analyze.py` |
| Prop. 4: counting learners (Witten–Bell orders 2–6, unbounded, PPM-C) | `reaction/counting.py`, `graph/counting.py`, `invention/counting.py` |
| Pre-registered gate (can the model use a shortcut it is handed?) | `reaction/gate.py`, `graph/gate.py` |
| Cor. 6: truncation and temperature | `reaction/decoding.py` |
| Label-free and family tilt | `reaction/tilt.py` |
| Weight decay (App. A.4, pre-registered) | `reaction/weight_decay.py` |
| Table 1, App. B Qwen tests P1–P4 | `qwen/train.py`, `qwen/evaluate.py`, `qwen/analyze.py` |
| Section 5 toy tests T1–T3, Addenda A and B | `invention/world.py`, `invention/evaluate.py`, `invention/analyze.py` |
| Section 5 Qwen tests L1–L3, Table D.1, Figure D.4 | `qwen/evaluate_families.py`, `qwen/analyze_invention.py` |
| App. C graph world | `graph/` |

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[test]"          # from-scratch experiments
pip install -e ".[qwen]"          # adds transformers for the Qwen2.5 experiments
pytest -q                         # about 20 seconds (Qwen tests skip without transformers)
```

The device is picked automatically (CUDA, then Apple MPS, then CPU); set `DD_DEVICE` to override it. Every
script writes to `$DD_RUNS` (default `./runs`), one directory per experiment:
`runs/<experiment>/{ckpt,results,logs}`.

## Retraining from scratch

Each recipe in `scripts/` lists every reported run in order. Steps whose output already exists are skipped,
so a recipe can be stopped and restarted.

```bash
bash scripts/reaction.sh          # Experiment 1, from scratch: 11 runs, counters, decoding, tilt, weight decay
bash scripts/invention.sh         # Experiment 2, toy models: 4 corpora x 4 family splits + seed replication
bash scripts/graph.sh             # Appendix C
bash scripts/qwen_reaction.sh     # Table 1: Qwen2.5 0.5B / 1.5B / 3B on the reaction world
bash scripts/qwen_invention.sh    # Figure 2 (b)-(e): Qwen2.5 0.5B-7B on the inventing corpora
python -m discovery_distance.paper_figures    # runs/figures/*.pdf (Figure C.1: runs/graph/results/fig_graph.pdf)
```

To run a single step:

```bash
python -m discovery_distance.reaction.train --name RW2 --world_seed 0 --seed 0
python -m discovery_distance.reaction.evaluate --ckpt runs/reaction/ckpt/RW2_s1000.pt
python -m discovery_distance.reaction.gate --ckpt runs/reaction/ckpt/RW2_s1000.pt
python -m discovery_distance.reaction.analyze
```

**Compute.**
- From-scratch models (0.9M–11.6M parameters) train in about an hour each, for 12k steps, on one GPU or an
  Apple-silicon Mac.
- Qwen2.5 fine-tuning runs 2,000 steps with the embeddings frozen. 0.5B–3B fit on one 48–80 GB GPU. 7B
  (untied embeddings, both frozen, fp32 AdamW) needs one 141 GB GPU.

**Determinism.** The worlds, corpora, test questions and training batches are fixed by their seeds. The
from-scratch training loop and the measurement code were checked against the code that produced the paper:
on the same seeds and checkpoints they give identical batches, weights (on CPU), samples and
measurements. The pre-registered analyses consume their bootstrap random streams in the original order, so
they reproduce the reported intervals exactly. GPU kernels are not bit-deterministic, so a retrained model
matches the paper's to within run-to-run noise rather than bit for bit.

## Names

| Paper | Code |
|---|---|
| shortcut | `shortcut` (a DEF line `DEF m o_x o_y [o_z] SEP`) |
| never-used family (the A+B shortcuts) | `world.new` (`held_out="pair"`); the robustness family is `held_out="triad"` |
| proposal bits A | `-log2 p_def_new` |
| main runs | `RW2` (world 0, model 0), `RW2r1` (1, 1), `RW2s2` (0, 2), `RW2r2` (2, 2) |
| Fixed / Inventing / Varied / Inventing 2× corpus | `--corpus fixed / inventing / varied / inventing2x` (pre-registered as A0–A3) |
| families H, C, D1–D4, U | `InventingWorld.members("H")` etc. |

## History

The code is Aaron Li's clean release of the project code, merged here with its original commit. The full research history, including pilots and earlier studies that are not in the paper, is in this repo's commits: see the [earlier project tree](https://github.com/vu-blaze-12/cs2823r-research/tree/b5c823bd8d93c7a77d1bb16f9837dc655566a756).
