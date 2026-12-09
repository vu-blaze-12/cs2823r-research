# Proposal: using $200 of OpenRouter credit and $100 of GPU compute

Goal: answer the two credibility gaps that every review round raised.
1. **Scale.** Our models are ≤ 11.6M parameters from scratch and one 0.5B fine-tune with a frozen embedding.
2. **External validity.** Do frontier-scale models show the same proposal suppression with intact recognition?

Everything below is pre-registered before data, in the same format as `experiments/pretrained2/PREREG.md`, and reuses existing scripts where possible.

Prices are from the OpenRouter models API, checked 2026-12-01. Costs are estimates with about 2× headroom.

---

## A. OpenRouter, ~$110: the in-context horizon in large models

**Question.** Does imitation *in context* produce the same pattern as imitation by training? The pattern is: proposal of never-seen ideas falls as the snapshot grows, while recognition of the right idea survives.

**Why this is the right use of API credit.**
- It is the only way to test 70B–1T-parameter models on our exact, verifiable task.
- The reaction world's text rendering (`pretrained2/textworld2.py`) uses invented verbs, so pretraining cannot have seen the held-out class.
- In-context learning is the regime in which frontier models are actually used on new problems.

**Design.**
- **Prompt.** The prompt is *k* snapshot documents drawn from P\* (the held-out class never appears), followed by a gap query or a comb query.
  - *k* ∈ {16, 64, 256}, at about 80 tokens per document, so prompts are about 1.3k–21k tokens.
  - 30 gap and 30 comb items, as in the pretrained arm.
- **Sampling.** 10 samples per (model, *k*, item), at temperature 1. Each sample is verified exactly.
- **Measures:**
  - the proposal rate of new-class DEF lines;
  - recognition, i.e. the solving share among new-class DEFs, against the direction-aware chance level;
  - success, where verified;
  - the comb-item success rate, as a check that the model actually imitates the snapshot.
- **Second condition: "invention hint".** One sentence in the system prompt says a definition not shown above may be needed. This is the in-context analogue of the novelty tilt.
- **Models.** These are cheap, large, and expose log-probabilities, so we also get P(first line starts "Define"):

| model | $/M input |
|---|---|
| Qwen3-235B-A22B | 0.14 |
| DeepSeek-V3.1 | 0.25 |
| Llama-3.3-70B | 0.59 |
| Llama-4-Maverick | 0.35 |
| GPT-4o-mini | 0.15 |

  One frontier closed model, Claude Haiku 5.5 (batch, $0.05/M input), can be added for breadth.
- **Pre-registered predictions.**
  - **(i)** The proposal rate on gap items falls with *k*.
  - **(ii)** Recognition stays above direction-aware chance at the largest *k*.
  - **(iii)** The invention hint raises gap success more than it lowers comb success.
- **Cost.** Mean prompt about 8k tokens × 60 items × 3 *k* × 10 samples × 2 conditions ≈ 29M input tokens per model, so $4–17 per model. Five models plus Haiku come to about $60–90; with pilots and retries, about $110.
- **Risk.** Chat models may not follow the trace format at small *k*. A $5 pilot with 2 models and 5 items gates the full run. Sampling-based rates have floors around 1%. That is enough for the comparisons we pre-register, but not for the bit-level distances we report locally.

## B. GPU, ~$40: the pretrained arm at 1.5B and 3B, embeddings unfrozen

**Why.** This removes three caveats every reviewer listed: a 0.5B-only pretrained model, a frozen tied embedding, and seeds that differ only in data order.

**Design.**
- `experiments/pretrained2` unchanged, except full fine-tuning (no frozen embedding) and the larger models.
- Qwen2.5-1.5B with 3 seeds, and Qwen2.5-3B with 2 seeds.
- Same Q1–Q4 and S1–S4, with Holm correction.

**Cost.** One 80 GB GPU (A100/H100) at about $2–3/h. On the M5, 0.5B took about 2.5 h to train and 3 h to evaluate per seed. An A100 is roughly 10× faster for this workload, so the 1.5B is about 1 h per seed and the 3B about 2 h per seed. That is about 8–12 GPU-hours, or about $25–35. Add $5 of storage and transfer.

## C. GPU, ~$35: a known-data study at 7B (OLMo-2) to replace Pythia ≤ 2.8B as the real-model anchor

**Why.**
- Pythia shows that absent findings are not approached, but only up to 2.8B.
- OLMo-2 releases its full training data (Dolma) and intermediate checkpoints, and infini-gram indexes Dolma. So the same zero-count verification and the same pre-registered contrasts (seen vs unseen; training and scale) can be run at 7B and 13B.

**Design.** Reuse `experiments/pythia/{items.py, verify.py, score.py, analyze.py}` with Dolma counts. Score about 100 items at 8–10 checkpoints each for 7B and 13B.

**Cost.** Inference only: about 1–2 GPU-hours per model plus download time. Call it 6–10 GPU-hours, or about $20–30.

## D. GPU, ~$20: settle the model-size question from scratch

**Why.** The current data (2/4/2 seeds at 0.9M/3.5M/11.6M) show no reliable size trend. A clean sweep at 0.9M, 3.5M, 11.6M and 45M, with 4 seeds each and matched learning rates, would either establish a trend or rule one out with tight intervals.

**Cost.** Small models, about 0.3–1 GPU-hour each, so about 8–10 GPU-hours, or about $20.

---

## Recommended order and budget

| priority | item | credit | what it buys |
|---|---|---|---|
| 1 | B: Qwen 1.5B/3B, full fine-tune | ~$40 GPU | removes the main reviewer caveats on the strongest real-model result |
| 2 | A: in-context horizon, 5–6 large models | ~$110 OpenRouter | tests the thesis at 70B–1T scale on the exact task |
| 3 | C: OLMo-2 7B/13B known-data study | ~$35 GPU | extends the Pythia anchor 2.5–5× in scale |
| 4 | D: from-scratch size sweep | ~$20 GPU | settles (or retires) the size question |
| — | reserve | ~$90 OpenRouter, ~$5 GPU | pilots, retries, and a possible second round of A |

**What I need from you before spending anything:**
- the OpenRouter API key, as an environment variable on this machine, not pasted into chat;
- which GPU provider the $100 is on, and how to authenticate;
- your go-ahead on the priorities, or a reordering.

Each item gets its pre-registration committed first.
