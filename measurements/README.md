# Measurements behind the paper

Per-question outputs of the paper's runs, laid out as the code writes them (`DD_RUNS=measurements`). `scripts/from_measurements.sh` recomputes the numbers and figures from these files without a GPU.

| Folder | Runs | Paper |
|---|---|---|
| `reaction/` | 4 main and 7 robustness runs from scratch, counters, truncation, temperature, tilt, weight decay | Section 4, App. B |
| `qwen_reaction/` | Qwen2.5-0.5B, 2 seeds | Table 1 (0.5B), Fig. 1(d) |
| `invention/` | toy models: 4 corpora × 4 splits, plus a second model seed; trigram counters | Section 5, App. D |
| `qwen_invention/` | Qwen2.5 0.5B to 7B on the inventing corpora | Section 5, Table D.1 |
| `graph/` | 5 runs and a label-smoothed control | App. C |

- **Not here:** the Qwen2.5-1.5B and 3B runs on the reaction world (Table 1 and Fig. 1(d)). Their raw outputs were not in the project repo. `scripts/qwen_reaction.sh` retrains them.
- **Converted files.** The runs were made with the earlier project code. Files and columns were renamed to match the code here, right-direction columns were computed from the saved per-shortcut masses, and most per-shortcut (`pc_*`) columns were dropped. The originals are in the [earlier project tree](https://github.com/vu-blaze-12/cs2823r-research/tree/b5c823bd8d93c7a77d1bb16f9837dc655566a756/surprisal/experiments).
- **Tilt.** `tilt.csv` and `tilt_sweep.csv` cover the final checkpoint only and come from the original sweep. `discovery_distance.reaction.tilt` needs a column that the original runs did not save, so it can't be rerun on these files.
- **Intervals.** Point estimates match the paper. Some bootstrap limits in Table B.1 differ by up to 0.15 bits, because the random stream differs.
