# Cross-family replication (prepared, not run)

`run.py` sends the byte-identical prompts of the short-prompt studies to a chat API. It is **dry-run by default**: without `--run` it makes no network calls and prints request and token counts (and a cost estimate when `--price-in` / `--price-out` are given). Nothing here has been run, because API calls cost money and need the project owner's approval.

**Proposed design** (to be pre-registered before any call):
- Models: one or two non-Claude families plus Claude via the raw API, which also tests the agent channel. 5 samples per prompt at temperature 1.
- Studies:
  - Pilot 10 (stated process; are decisions equal to the exact posterior?);
  - Pilot 13 (frequency-only reliabilities);
  - Pilot 14 (closed-world bias);
  - Pilot 11 verbal and Pilot 15 (real-conflict compression).
- Size: 4,460 requests per model, about 1.3M input and 3.6M output tokens (estimated at 800 output tokens per request).
- Outputs go to `api/out/<study>_raw_<model>.jsonl` in the collectors' format (`id`, `prob`/`node`, `response`, `audit_ok`, plus `sample`). The studies' `analyze.py` scripts read `raw_<model>.jsonl`. Point them at these files (averaging or per-sample) as fixed in the pre-registration.
