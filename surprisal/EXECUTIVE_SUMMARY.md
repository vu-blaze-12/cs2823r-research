# Executive summary: *Discovery Distance*

*How imitation training moves language models away from ideas absent from their data.*
Aaron Li and Viraj Singh; supervised by Zi Wang. Harvard CS 2823r. Status as of 27 Nov 2026 (final).

---

## The question

Benchmarks for "AI for science" ask whether a model reaches a discovery, not how far away it was. We define the **distance** to a discovery as the bits the model is missing, −log₂ P(discovery), measured with a verifier. We then ask what ordinary language-model training, which is imitation of a fixed snapshot of text, does to that distance for three kinds of discovery: ones the snapshot contains, ones that **recombine** what it contains, and ones that need an idea the snapshot **never uses**. The last kind is what discovery usually requires.

## Seven findings

**1. Imitation moves models away from never-used ideas, while recombinations become trivial.**
- **Setting.** Synthetic "reaction worlds" where the training process is known exactly, so distances can be computed exactly.
- **Result.** From 1k to 12k steps, distance to discoveries that need a never-used idea rises **+7.5 to +11.0 bits** (3.5M and 11.6M models) and +4.6 to +6.1 bits (0.9M). 95% CIs exclude 0, and 35–40 of 40 problems rise in every unsmoothed run (34/40 in the label-smoothed control). Recombinations fall to about 0.01 bits.
- **Replication.** The effect holds across 4 seeds, a second held-out idea class (2 seeds) and three model sizes.
- **Model size.** Recession occurs at every size, but there is no reliable size trend (the ordering reverses between seeds).

**2. Training suppresses *proposing* the right idea, not *recognising* it.**
- **Recognition stays.** When a model writes a never-used definition, among direction-consistent candidates it picks the solver 55–81% of the time, against 24–26% chance (38–49% for the second class). This holds or rises through the main training runs. It erodes only slowly in long runs without weight decay, staying above twice chance.
- **Proposal is what falls.** The growth in distance is mostly the model ceasing to propose anything new: 51–86% of the rise in the main runs (+6.4 bits [+3.8, +9.0] across seeds). The choice among new ideas changes much less.
- **By level of specificity.** Splitting distance exactly by level (*whether* to propose, *which class*, *which idea*, *how*) shows the same thing in all 12 runs, including the pretrained model. The *whether* term rises by 3.5–8.9 bits, while *which class* and *which idea* stay below their chance levels.
- **Theory.** We prove this "suppression without forgetting" for log-linear policies. The penalty for absence lands on a class-level offset that the features judging an idea's fit never see.

**3. The cost: the best checkpoint for discovery is an early one.**
- **Yield collapse.** With a verifier and 16,384 samples per problem, the share of never-used-idea problems solved falls from **0.94–1.00** at the best early checkpoint to **0.19–0.60** at 12k. Meanwhile, ordinary per-sample success climbs to 0.99.
- **Truncated decoding.** Under the samplers people use (top-p, min-p), these discoveries become **unreachable at any budget** by the end of training, while every recombination stays reachable.

**4. One decoding parameter recovers part of it, because the knowledge survives.**
- **Method.** Up-weight, by one factor 2^β, definitions that never occur in the training corpus. β is chosen on ordinary problems only, keeping ≥ 99% of their success.
- **Result.** Final-model coverage rises from 0.19–0.53 to **0.63–0.84** in the label-free version, and to 0.73–0.94 if the tilt is limited to the right class. The closed form matches direct sampling.
- **Why it works.** Two signals survive training:
  - **need detection:** 10–48× more weight on new definitions where one is needed;
  - **selection:** the model still prefers the right new definition.
- **Caveats.** Keeping an early checkpoint to propose ideas still beats the tilt. At web scale the "never in the corpus" set is far larger, so gains will be diluted. Temperature is a poor substitute: the tilt dominates it on the accuracy–coverage trade-off.

**5. A pretrained language model shows the same pattern (pre-registered; two seeds; all four predictions supported).**
- **Setting.** Qwen2.5-0.5B fine-tuned on a text version of the reaction world.
- **Proposal.** It learns to stop proposing new ideas: +5.7 bits [+4.4, +7.0].
- **Recognition.** It learns, then keeps, recognition: +0.46 above chance at the end.
- **Need detection.** It learns when an idea is needed: 4.5–11.7×. Like recognition, this is at chance before fine-tuning, so both are learned from the snapshot, not inherited from pretraining.
- **Yield.** Discovery coverage (1k samples) **peaks at step 500 (0.77–0.96) and falls to 0.20–0.42** by step 2000. From that peak, distance rises +5.2 bits [+3.8, +6.8], mostly through proposal (exploratory).
- **Truncation.** Under top-p 0.95, reachable gap problems fall by 0.87 while recombinations stay reachable. The pre-set control, recombination reachability ≥ 0.95, is met exactly at its threshold.
- **Tilt.** The novelty tilt restores +0.32 coverage, or +0.21–0.22 label-free.
- **Extra seeds (not pre-registered).** Three further seeds (one partial) agree in direction on everything. The label-free rescue is about +0.21 at N = 1024 in four of five seeds, and +0.06 in the seed whose coverage collapsed furthest.
- **Interim record.** On seed 0 alone, the truncation prediction narrowly missed its control threshold. That interim verdict is kept on record; the pre-registered two-seed test supports it.

**6. Real models with known training data agree** (Pythia 160M–2.8B; 2021–2025 findings with zero count in context in the training data; pre-registered; kept in the repo but dropped from the current paper draft).
- **Findings the data contain** come closer with training (−7.2 bits) and scale (−1.6 bits per doubling).
- **Absent findings** come closer more slowly: combinational ones at roughly half the seen rate late in training (−0.53 bits [−0.89, −0.18]), concept-requiring ones not significantly. They are never preferred over distractors (0.10–0.17 against 0.20 chance).
- **Caveat.** This is slow approach without preference, not a recession. Our pre-registered late-recession prediction failed.

**7. A corpus that keeps inventing slows the recession but does not stop it** (pre-registered; toy transformers and Qwen2.5 0.5B–7B).
- **Setup.** 28 of 120 concepts debut during training, so the model watches new ideas appear while a held-out class is never invented.
- **Toy models.** Ideas not yet invented still recede before their debut, and the held-out class still recedes, though less. All three tests replicate at a second model seed.
- **Variety, not arrival.** The corpus's variety protects the held-out class by about 3 bits beyond a counting model. Using the same concepts from the start protects equally, and doubling the invention rate adds nothing.
- **Qwen2.5.** The protection and the held-out recession hold at 0.5B, 1.5B, 3B and 7B (7B: one seed per arm). Ideas not yet invented do *not* recede before their debut, although the same concepts do recede in a corpus that never invents.

## The theory

- **Rational horizon.** Any imitator that converges to its data must give vanishing probability to moves the data never make. A Bayesian or counting imitator does so at exactly *j* bits per doubling of data, where *j* is the number of context levels at which the move is unseen. The transformers' rates fall inside this range. This is what imitation means, not a neural-network pathology.
- **Suppression without forgetting.** This explains finding 2.
- **The optimizer sets the shape.** In a pre-registered test, all four predictions held:
  - without weight decay, suppression grows at +2.3 bits per doubling [+1.3, +3.4];
  - with weight decay 0.03, at +1.55;
  - with weight decay 0.1 its late slope is +0.04 bits per doubling [−0.40, +0.52], at about 13 bits, which is still enough to collapse yield.
- **Decoding.** An exact identity (1/T plus a Rényi-entropy term) accounts for how temperature changes the recession, and truncation provably creates a hard wall. Empirically, the tilt dominates temperature.
- **Measurement.** A hint is worth its pointwise mutual information, and a *V*-bit hint certifies that every equally good route costs at least *V* bits.

## How rigorous this is

- **Pre-registration.** The Pythia study, the weight-decay test and the pretrained arm were all pre-registered, with deviations logged and dated. The from-scratch tilt's closed form was checked by direct sampling. We use item-bootstrap and seed-level CIs, with Holm correction where pre-registered.
- **Seven rounds of independent adversarial review,** each scored as a NeurIPS submission: 4 → 4 → 4 → 5 → 6 → 6 → **7 (accept)**. The final rise came from the pretrained-model results.
  - The last four audits checked 37, 45, 41 and about 120 values against source files.
  - Each found zero or a handful of small reporting mismatches, all corrected; none changed a conclusion.
- **Claims withdrawn when the evidence did not hold:**
  - an "interpolation-specific acceleration";
  - "inferable ideas erode more";
  - "recognition erodes" (a chance-level artefact);
  - "temperature slows recession by exactly 1/T";
  - a model-size trend;
  - several Pythia overclaims.

## What was built

- **A measurement toolkit:** exact distances, hint value, invention and exploitation bits, reachability under truncated decoders, and the novelty-tilt decoder.
- **Two synthetic worlds with exact training processes:** the reaction world (centrepiece), and a graph world where models also cannot *use* new definitions.
- **Real-model studies:** Pythia, ChronoGPT yearly-cutoff models, Countdown hints on Qwen, and two Qwen-0.5B fine-tunes.
- **Documents:**
  - a 9-page NeurIPS paper (`paper/main.pdf`);
  - a full long-form write-up generated from the same sources (`paper/full_writeup.pdf`);
  - this summary, the README and per-experiment result files.

  Obsolete experiments are archived (`CLEANUP.md`).

## Limitations

- **Scale.** Models trained from scratch are 0.9–11.6M parameters. Real-model evidence covers Pythia ≤ 2.8B and 0.5B fine-tunes; the pre-registered pretrained arm has two seeds that share initial weights.
- **Synthetic settings.** The strongest results are synthetic, because exact distances need a known training process.
- **The tilt at scale.** Its benefit will shrink where the never-seen set is huge.
- **Seeds.** Some arms have two seeds or one (the weight-decay arms).

## Next

- **Final review.** One more independent review of the finished draft.
- **Optional strengthening.** More seeds and a larger pretrained model.

**Bottom line.** Imitation training brings a model ever closer to everything its data does, and predictably further from ideas its data never uses, even while the model can still recognise them. The cost is concrete: discovery is best from early checkpoints, and standard decoders make such discoveries unreachable. It is partly reversible: because recognition and need detection survive, a one-parameter decoding change recovers part of the loss. This now holds in a pretrained language model as well as in small models trained from scratch.
