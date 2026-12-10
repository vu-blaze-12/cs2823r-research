# Discovery distance: how imitation training moves models away from ideas absent from their data

*Aaron Li and Viraj Singh. Supervised by Zi Wang. Harvard CS 2823r.*

Paper: [`paper/main.pdf`](paper/main.pdf) (NeurIPS format, 61 pages including appendices and checklist).

## The question

Benchmarks for AI-driven science report whether a model reaches a discovery, not how far away it was. We measure the distance from a model to a verifier-defined discovery D as the bits it is missing, S(D | q) = −log₂ P(D | q). Each bit doubles the budget that best-of-N search needs to find D. We then ask what imitation training (next-token prediction on a fixed snapshot of knowledge) does to discoveries the snapshot never makes.

## Findings

1. **Imitators recede from what their data never do, and this is rational.**
   - Any imitator that converges to its data must assign vanishing probability to moves the data never make.
   - A Bayesian or counting imitator recedes at *j* bits per doubling of data, where *j* is the number of context levels at which the move is unseen.
2. **Reaction world** (a synthetic world whose data-generating process is known exactly; a never-used idea is usable once written down).
   - **Recognition survives.** Small transformers keep preferring the *right* never-used idea when they do propose one: 1.5–3.1× a direction-aware chance level.
   - **Proposal is suppressed.** Training teaches them to stop proposing any new idea. Distance to such discoveries rises by 7.5–10.9 bits in four runs, while recombinations of known ideas become nearly free.
3. **Search finds less as imitation improves.**
   - Best-of-16,384 search with a perfect verifier solves 87–98% of these problems early in training and 19–53% at the end.
   - Under top-p or min-p decoding nearly all become unreachable.
   - One decoding scalar (novelty-tilted decoding), chosen without labels, recovers part of the lost coverage.
4. **Weight decay makes the recession level off** (pre-registered). Without weight decay it keeps rising.
5. **A pretrained model shows the same pattern.** Qwen2.5-0.5B fine-tuned on the reaction world, pre-registered, two seeds: all four predictions are supported.
6. **Real models with known training data** (kept in the repo, not in the current paper draft). On 35 Pythia checkpoints, 2021–2025 findings with zero count in the Pile come closer about half as fast as findings in the data and are never preferred over distractors. The pre-registered recession prediction failed.
7. **A corpus that keeps inventing** (pre-registered, with five addenda).
   - **Setup.** 28 of 120 concepts debut during training.
   - **Toy models.** The held-out class still recedes, though less, and ideas not yet invented recede before their debut.
   - **Variety, not arrival.** The corpus's concept variety protects the held-out class by about 3 bits beyond a counting model. Using the same concepts from step 0 protects equally, and doubling the invention rate adds nothing.
   - **Qwen2.5 (0.5B–7B; 7B at one seed per arm).** Protection and held-out recession replicate at every size. Ideas not yet invented do *not* recede before their debut.

## Layout

```
paper/                LaTeX source, compiled PDF, the 28 figures it includes, and 5 figure scripts
experiments/          one directory per experiment (names kept as the paper cites them)
gpulock.py            local GPU-slot lock used by the run scripts (python gpulock.py -- CMD)
requirements.txt
```

| Directory | Experiment | Paper | Main entry points |
|---|---|---|---|
| `experiments/synthetic2/` | **Reaction world** (centrepiece): worlds, model, training, measurement, gate, decoding (truncation, temperature, novelty tilt), rational counting baselines, weight-decay test | §4, §5; App. F, G | `train2.py`, `evaluate2.py`, `gate2.py`, `analyze_v3.py`, `novelty_tilt.py`, `trunc_eval.py`, `temp_eval.py`, `wd_eval.py` / `wd_analyze.py`; run recipes `run_*.sh` |
| `experiments/discovery_yield.py` | Discovery yield (best-of-N coverage) across checkpoints, both worlds | §5; App. G | `python discovery_yield.py` |
| `experiments/synthetic/` | **Graph world** (harder second world): training, measurement, usability gate, counting baselines | §8; App. H | `train.py`, `evaluate_macro.py`, `diagnose_macro.py`, `ngram_order.py`, `analyze_e2_horizon.py`; `run_*.sh` |
| `experiments/pretrained2/` | **Qwen2.5-0.5B fine-tuned on the reaction world** (pre-registered, `PREREG.md`) | §6; App. I | `train.py`, `evaluate.py`, `analyze.py`, `secondary.py`, `explore_500_2000.py`; `run_all.sh` |
| `experiments/invention/` | **A corpus that keeps inventing** (pre-registered, `PREREG.md` with Addenda A–E; frozen hashes in `prereg_frozen/`): toy grid and Qwen2.5 ladder 0.5B–7B | §7; App. J | toy: `../synthetic2/world2d.py`, `../synthetic2/train2.py`, `eval_inv.py`, `count_baseline.py`, `analyze.py`, `make_fig_invention_extra.py`; Qwen: `qwen/run_ladder.sh`, `qwen/train.py`, `qwen/eval_classes.py`, `analyze_ladder.py`; cloud job scripts in `c3/` |
| `experiments/pythia/` | **Known-data cutoffs on Pythia** (pre-registered) | not in the current draft | `items.py`, `verify.py`, `score.py`, `analyze.py`, `plots.py` |
| `experiments/theory/` | Numerical checks of the theorems; log-linear concept world | App. E, N | `concept_loglinear.py`, `ta_*.py`, `tb_*.py` |
| `experiments/pretrained/` | Qwen2.5-0.5B fine-tuned on the graph world (truncation wall) | App. M | `train.py`, `evaluate.py`, `trunc_qwen.py`; `run_all.sh` |
| `experiments/countdown/` | Supporting validation: hint value and idea vs execution on Countdown (Qwen) | App. K | `make_instances.py`, `run_main.py`, `scale.py`, `idea_exec.py`, `analyze.py` |
| `experiments/chrono/` | Supporting validation: yearly-cutoff ChronoGPT models | App. L | `pipeline.py`, `score.py`, `analyze.py`, `plots.py` |

Every experiment directory keeps its `RESULTS.md`, which records the numbers the paper reports and the exact commands and runs behind them. The directories with pre-registered tests also keep their `PREREG.md`.

## Running

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
cd experiments/synthetic2
../../.venv/bin/python train2.py --name RW2 --version v2 --seed 0 --world_seed 0     # one reaction-world run
../../.venv/bin/python evaluate2.py --ckpt ckpt/RW2_s1000.pt --max_items 40         # measure a checkpoint
```

- **Paths.** Scripts are run from their own directory. Shared modules are found via sibling directories: the Qwen and invention code put `experiments/synthetic2` and `experiments/synthetic` on `PYTHONPATH`. Checkpoints go to `ckpt/` and measurements to `results/`, created on first use.
- **Run recipes.** The `run_*.sh` files are the recipes for every reported run; they call the Python scripts through `gpulock.py`.
- **Compute.**
  - From-scratch models (0.9–11.6M parameters) train on one consumer GPU or Apple-silicon Mac.
  - The Qwen ladder ran on rented L40, H100 and H200 GPUs (`experiments/invention/c3/`). 7B fine-tuning needs a single 141 GB H200 (fp32 AdamW, embeddings frozen).
  - The cloud job scripts in `c3/` unpack a code archive whose paths start with `surprisal/experiments/`. When repackaging from this folder, keep that prefix or edit `ROOT`.
- **Building the paper.** `cd paper && latexmk -pdf main.tex`.

## Not included

This folder holds code and the paper only. Training checkpoints, raw per-item measurements, run logs and cached model outputs are not included; they live in the full project repository (`surprisal/`; the invention-experiment CSVs are packed in `surprisal/experiments/invention/data/`). Every number in the paper can be regenerated from the code here; doing so needs the GPU time above.
