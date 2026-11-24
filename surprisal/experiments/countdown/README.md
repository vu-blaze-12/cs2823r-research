# Countdown hint-value probe

Rerun (from `surprisal/`; every GPU job goes through the shared lock):

```
PY=.venv/bin/python; L="$PY gpulock.py --"; D=experiments/countdown
$PY $D/make_instances.py                                   # pool of solvable instances  -> data/pool.jsonl
$L $PY $D/screen.py --model 1.5b --k 120                   # 48-sample difficulty screen -> data/screen_1.5b.jsonl
$PY $D/select_instances.py --model 1.5b --k 40 --n0 512    # stratified pick             -> data/selected_1.5b.json
$L $PY $D/run_main.py --model 1.5b                         # all arms, checkpointed      -> data/main_1.5b.jsonl
$PY $D/analyze.py --model 1.5b && $PY $D/plots.py --model 1.5b
```

Files: `countdown.py` (exact verifier, solver, step parser), `lm.py` (prompt, T=1 sampler,
teacher-forced surprisal), the scripts above, and `RESULTS.md` (the write-up).

Scale comparison (same items, 4 arms): `experiments/countdown/run_scale.sh` (0.5B, 3B-4bit), then `$PY $D/scale.py`.
