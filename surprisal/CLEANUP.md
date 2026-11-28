# Cleanup of obsolete experimentation (2026-11-26)

Rule used: a file is kept if the paper (`paper/*.tex`), a README/RESULTS/DECODING/PREREG/DESIGN doc, or a kept
script (import, input path or glob) uses it, or if it is needed to regenerate a reported number. Each candidate
was checked with a basename/import grep over every `.tex`, `.md`, `.py`, `.sh` file in `surprisal/`
(excluding `.venv`, `ckpt`, `logs`), and by reading the code that writes or globs it.

## Archived (moved to `archive/<same path>`; `archive/` is git-ignored), 13 files, 0.9 MB

| Path | Why it is obsolete |
|---|---|
| `experiments/synthetic2/figures/fig_W2_horizon_RW2r1.png` | Single-run `analyze2.py` output; superseded by `fig_W2_horizon_RW2_RW2ls_RW2r1.png`. No references. |
| `experiments/synthetic2/results/summary_RW2r1.json` | Same single-run invocation; superseded by `summary_RW2_RW2ls_RW2r1.json`. No references. |
| `experiments/synthetic/figures/fig_E2_horizon_XM3_XM3L.png` | Intermediate `analyze_e2_horizon.py` invocation; superseded by `..._XM3_XM3r1_XM3L.png`. No references. |
| `experiments/synthetic/figures/fig_E2_horizon_XM3_XM3r1.png` | Same; only mentioned in LOG.md history. |
| `experiments/synthetic/results/E2_horizon.csv` | Old untagged output; the script now writes `E2_horizon_<TAG>.csv` (`E2_horizon_XM3.csv` is the one used). Read by no script. |
| `paper/figures/fig_E2_horizon_XM3_XM3r1_XM3L.png` | Not `\includegraphics`'d; identical copy remains in `experiments/synthetic/figures/`. |
| `paper/figures/fig_tradeoff.{pdf,png}` | Not included; stale (05:59) copies of `experiments/synthetic2/figures/fig_tradeoff.*` (10:51). The trade-off is now panel (c) of `fig_yield_v3.pdf`. |
| `paper/figures/fig_yield.pdf`, `paper/figures/make_fig_yield.py` | Old yield figure (`fig:yield_old`) no longer in the paper; replaced by `fig_yield_v3.pdf` / `make_fig_yield_v3.py`. |
| `experiments/countdown/fig6_idea_vs_exec_1.5b_vs_3b.png`, `summary_idea_exec_1.5b_vs_3b.json` | Idea-vs-execution test against the 3B 4-bit model; superseded by the pre-registered bf16 version (`..._3b16`), which the paper and RESULTS.md cite. |
| `experiments/chrono/results/analyze.err` | Empty stderr file. |

To restore any of them: `mv archive/<path> <path>`.

## Deleted (large regenerable binaries), 9.6 GB

| Path | Size | Regenerate with |
|---|---|---|
| `experiments/pretrained/ckpt/Q05_s50.pt` | 1.26 GB | `bash experiments/pretrained/run_all.sh` (training is skipped only if `ckpt/Q05_s1000.pt` exists, so it retrains all five) |
| `experiments/pretrained/ckpt/Q05_s100.pt` | 1.26 GB | same |
| `experiments/pretrained/ckpt/Q05_s200.pt` | 1.26 GB | same |
| `experiments/pretrained/ckpt/Q05_s500.pt` | 1.26 GB | same |
| `experiments/pretrained/ckpt/Q05_s1000.pt` | 1.26 GB | same |
| `experiments/chrono/weights/chrono-gpt-v1-2006.safetensors` | 3.72 GB | `python experiments/chrono/stream_fetch.py 2006` (HF download). Leftover of the vintage sweep: the pipeline deletes each vintage after scoring, and `results/raw/v2006.jsonl` is already scored. |

All evaluation outputs of the Qwen graph-world run (`results/Q05_*`, `E2_pretrained_Q05*`, `trunc_Q05.csv`) are
kept, and `trunc_qwen.py` (the last reader of these checkpoints) had already finished. Nothing in
`experiments/pretrained2/` reads `experiments/pretrained/ckpt`. Both files were checked with `lsof` before deletion.
Note: `df` may not show the freed space at once (APFS purge / local OS-update snapshots).

## Kept, and why (short)

- **All of `experiments/synthetic2/` code, run scripts and results.** `world2.py` is imported by `common2.py`,
  `evaluate2.py`, `train2.py`; `analyze2.py` is cited in an appendix caption; `diag2.py` is the v1 diagnosis the
  paper reports. All `run_*.sh` are cited in LOG.md and are the only provenance for runs in the paper
  (`run_v3.sh` is the only script that trains RW2t; `run_wd.sh` trains RW2c_wd0.1; `run_temp.sh` produced
  `temp_RW2_s500.csv`, which `analyze_temp.py` globs). `RESULTS_v3.md` is a 263-byte interim stub with no
  references; kept as instructed, but it could be archived.
- **RW (v1) checkpoints and results** (`ckpt/RW*.pt`, 78 MB; `gate_RW_*.json`, `RW_s500_*`): the paper's
  reaction-world appendix reports v1's failed gate (Table `tab:w2gate`).
- **All graph-world checkpoints** (`experiments/synthetic/ckpt`, 1.3 GB), including XM (v1, `m Y`) and XM2: the
  appendix reports both. `XM_latest.pt` / `XM2_latest.pt` (83 MB) are resume states of those stopped runs.
- **Outputs that kept scripts regenerate** (e.g. `synthetic/figures/fig4_*`, `fig5_*`, `results/M_hints_merged_*`
  from `analyze.py`; `theory/ta_theta_tab.npy` from `ta_query_horizon.py`): archiving them is pointless.
- **Raw sample dumps that back reported numbers**: `countdown/data/main_*.jsonl` (23 MB, git-ignored; inputs to
  `analyze.py`/`scale.py`/`idea_exec.py`), `chrono/results/raw`, `pythia/results/raw` and the documented
  `pythia/results/invalid_1.4b_bin/` quarantine.
- **Notes, LOG.md, paper reviews/outlines, logs/** (git-ignored internal history).
- **Untouched**: `experiments/pretrained2/` (GPU job running), `.venv/`, `.locks/`, anything outside `surprisal/`.

## Checks after cleanup

- `py_compile` of every kept `.py` in `experiments/` and `paper/figures/`: OK.
- `import common2, evaluate2, world2, world2b, world2c, model2, gate2, infer2` (SYN_DEVICE=cpu): OK.
- `wd_analyze.py` and `novelty_tilt.py 0.01` run end-to-end (inputs present).
- `latexmk -g -pdf main.tex`: builds, 52 pages, no missing files or LaTeX errors.

- 2026-11-26: also archived `experiments/synthetic2/RESULTS_v3.md` (263-byte INTERIM stub, unreferenced; superseded by DECODING.md, WD_PREREG.md and logs/analyze_v3.out).
- 2026-11-26 ~22:20: final pass. `experiments/pretrained2/logs/smoke/` and `logs/profile/` are kept: PREREG.md cites them as the record of an aborted step-0 evaluation and of the profiling behind the estimator change (100 KB). The pretrained2 checkpoints (10 GB, QRW0–QRW2) are kept until the QRW2 extension is analysed; afterwards they can be deleted and regenerated with `run_all.sh` / `run_seed2.sh` (about 6 h per seed). The 142 untracked `synthetic2/results/*` files are all outputs read by `analyze_v3.py`, `wd_analyze.py`, `analyze_temp.py` or the decoding scripts; none is obsolete.

## Wrap-up, 2026-11-27 ~13:00 (the user ended the loop: "condense everything you're not using anymore")
- **Deleted:** `experiments/pretrained2/ckpt/QRW{0..4}_s*.pt` (30 files, 20 GB; bf16 deltas over Qwen2.5-0.5B). All results are saved in `experiments/pretrained2/results/` and the logs.
  - Regenerate the pre-registered seeds with `run_all.sh` (QRW0/QRW1) and the extension seeds with `SEED=k ./run_seedN.sh`. Each takes about 2.5 h of training plus 3 h of evaluation on one M5.
  - The base model is re-downloaded from the HF cache.
- **Stopped:** QRW4 (extension) after steps 500/1000/2000 had been evaluated. Its 50/100/200 evaluations were never run (see `experiments/pretrained2/RESULTS.md`).
- **Kept:**
  - from-scratch checkpoints, `experiments/synthetic2/ckpt` (1.5 GB) and `experiments/synthetic/ckpt` (1.3 GB), so the CPU analyses (`trunc_eval.py`, `absent_tilt.py`, `renyi_check.py`, `wd_eval.py`) can be rerun without retraining;
  - all result tables and logs;
  - `archive/` (0.9 MB).
