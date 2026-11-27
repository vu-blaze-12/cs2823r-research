# Cleanup of obsolete experimentation (2026-11-27)

**Rule** (adopted from `surprisal/CLEANUP.md`). A file is kept if any of the following holds:
- the paper (`paper/latex/*.tex`), a README, PLAN or EXPERIMENTS document, or a kept script refers to it;
- it is needed to regenerate a reported number;
- it is a pilot's pre-registration, collector, analysis or raw data.

Candidates came from a basename/stem grep of all 1,247 tracked files against every `.py`, `.md`, `.tex`, `.sh` and `.json` file in `conflict/`. Each hit was then read.

## Removed
| Path | Why |
|---|---|
| `pilot30`–`pilot34/todo_*.json` (55 files, git-ignored) | Relay queues of finished pilots. Each collector regenerates `todo_resume_*.json` from the prompts and transcripts. |
| `scale/haiku_todo.json` | A relay queue from the first scale run (Pilots 1–14 era); superseded by the collected results. |
| `pilot/__pycache__/` | Bytecode. |
| Relay worktrees (`.claude/worktrees/agent-*`) | Removed after every batch with `audit/rm_worktrees.sh`; none remain once a pilot is collected. |

## Kept, although no file names them
- `longctx/compare5.py`, `compare6b.py`: compute the Tier 5 and Tier 6b confirmatory tests in the Holm table.
- `pilot25/named_ci.py`: the CI for Sonnet's named slope in the slopes figure.
- `paper/fig_*.py`, `paper/holm.py`, `paper/discrimination.py`: generate figures and tables in the paper.
- `pilot*/analysis_stdout*.txt`: the record of each analysis's single run.
- `sim/tests/*`: unit tests of the decision-theory code.
- `natural/authority/raw/*`, `natural/v2/raw.json`, `natural/v2/scripts/detail_batches.json`: cached API responses that the build scripts read (re-fetching would hit external services).
- `longctx/archives*/` (git-ignored, 110 MB): rendered long-context stimuli, regenerable by `make_prompts*.py` but kept so transcripts can be checked byte for byte.
- `theory/audit_scripts/*`, `theory/checks/*`, `revealed/results/power_*.txt`: proofs-by-computation and power analyses cited in the appendix.

## Superseded results that stay, by design
Exposed-channel pilots (15–27) and failed or superseded analyses stay in the repository and in the paper's appendix. The paper reports them as failed replications or channel-exposed results, and removing them would hide that record.
