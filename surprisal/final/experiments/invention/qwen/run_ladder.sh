#!/usr/bin/env bash
# One Qwen ladder run on the invention world (run spec new-experiment.pdf, "Qwen size ladder"):
# self-test, train, then evaluate step 0 (base model, few-shot) and every checkpoint with eval_classes.py,
# deleting each checkpoint once its CSV is written.  Kept in OUTDIR: results/*.csv, logs/ (training jsonl,
# stdout logs, self-test).  No checkpoint is kept (the final one included).
#
#   run_ladder.sh SIZE ARM SEED OUTDIR        SIZE in 0.5B 1.5B 3B, ARM in A0 A1, SEED in 0 1
#
# Environment (all optional):
#   PYTHON        python executable (default: python)
#   PT_DEVICE     cuda | mps | cpu (default: auto, cuda > mps > cpu)
#   HF_HOME / HF_HUB_CACHE   Hugging Face cache (models download at runtime)
#   SPLIT_SEED    world split seed (default 0)
#   N_ITEMS       items per test type (default 30)
#   EVAL_STEP0    1 = evaluate the base model at step 0 (default 1; identical for both arms and seeds of a size)
#   STEPS, SAVE_AT, STOP_AFTER, RESUME_EVERY, EXTRA_TRAIN_ARGS   training overrides (smoke tests only);
#                 RESUME_EVERY defaults to 0 here: the resume state is 12 bytes per trainable parameter
#                 (~33 GB at 3B) and a restarted cloud job on a fresh disk cannot use it anyway.
# Resumable: a step whose CSV exists is skipped; if every CSV exists training is skipped.
set -euo pipefail

if [ $# -ne 4 ]; then
    echo "usage: $0 SIZE ARM SEED OUTDIR" >&2; exit 2
fi
SIZE=$1; ARM=$2; SEED=$3; OUT=$4
case "$SIZE" in 0.5B|1.5B|3B|7B) ;;   # 7B: PREREG Addendum D
 *) echo "bad SIZE $SIZE" >&2; exit 2;; esac
case "$ARM" in A0|A1|A2) ;; *) echo "bad ARM $ARM" >&2; exit 2;; esac   # A2: PREREG Addendum C

HERE=$(cd "$(dirname "$0")" && pwd)
EXP=$(cd "$HERE/../.." && pwd)
export PYTHONPATH="$EXP/synthetic2:$EXP/synthetic${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONUNBUFFERED=1
PY=${PYTHON:-python}
SPLIT=${SPLIT_SEED:-0}
N_ITEMS=${N_ITEMS:-30}
EVAL_STEP0=${EVAL_STEP0:-1}
STEPS=${STEPS:-2000}
SAVE_AT=${SAVE_AT:-50,100,200,500,1000,2000}
RESUME_EVERY=${RESUME_EVERY:-0}
NAME="Q${SIZE}_${ARM}_split${SPLIT}_seed${SEED}"

mkdir -p "$OUT/logs" "$OUT/results" "$OUT/ckpt"
OUT=$(cd "$OUT" && pwd)
LOG="$OUT/logs/${NAME}_driver.log"
say() { printf '[%s] %s\n' "$(date -u +%FT%TZ)" "$*" | tee -a "$LOG"; }
csv_for() { echo "$OUT/results/${NAME}_s$1_classes.csv"; }

say "run $NAME: size $SIZE arm $ARM seed $SEED split $SPLIT steps $STEPS save_at $SAVE_AT device ${PT_DEVICE:-auto}"
"$PY" -c "import torch, transformers; print('torch', torch.__version__, 'transformers', transformers.__version__, 'cuda', torch.cuda.is_available())" 2>&1 | tee -a "$LOG"
command -v nvidia-smi >/dev/null && nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | tee -a "$LOG" || true

# 1. tokenizer / round-trip / verifier self-test for the pinned tokenizer (stop on failure)
"$PY" "$HERE/textworld2.py" --size "$SIZE" --split_seed "$SPLIT" --arm "$ARM" > "$OUT/logs/${NAME}_selftest.log" 2>&1 \
    || { say "SELFTEST FAILED, see logs/${NAME}_selftest.log"; exit 1; }
say "$(tail -1 "$OUT/logs/${NAME}_selftest.log")"

# 2. step 0: base model with the few-shot prompt
if [ "$EVAL_STEP0" = 1 ]; then
    f0="$OUT/results/${NAME}_s0_fs_classes.csv"
    if [ ! -f "$f0" ]; then
        say "evaluating step 0 (base model, few-shot)"
        "$PY" "$HERE/eval_classes.py" --size "$SIZE" --step 0 --arm "$ARM" --split_seed "$SPLIT" \
            --max_items "$N_ITEMS" --out "$f0" 2>&1 | tee -a "$OUT/logs/${NAME}_eval.log"
    fi
fi

# 3. train (skipped if every checkpoint is already evaluated)
need_train=0
for step in ${SAVE_AT//,/ }; do
    [ -f "$(csv_for "$step")" ] || need_train=1
done
if [ "$need_train" = 1 ]; then
    say "training"
    train_args=(--size "$SIZE" --arm "$ARM" --split_seed "$SPLIT" --seed "$SEED" --name "$NAME" --out "$OUT"
                --steps "$STEPS" --save_at "$SAVE_AT" --resume_every "$RESUME_EVERY")
    [ -n "${STOP_AFTER:-}" ] && train_args+=(--stop_after "$STOP_AFTER")
    # shellcheck disable=SC2206
    [ -n "${EXTRA_TRAIN_ARGS:-}" ] && train_args+=($EXTRA_TRAIN_ARGS)
    "$PY" "$HERE/train.py" "${train_args[@]}" 2>&1 | tee -a "$OUT/logs/${NAME}_train.out"
    say "training done"
fi

# 4. evaluate every checkpoint, deleting each once its CSV exists (EVAL_ORDER: optional priority order, Addendum D)
EVAL_ORDER=${EVAL_ORDER:-$SAVE_AT}
for step in ${EVAL_ORDER//,/ }; do
    f=$(csv_for "$step"); ck="$OUT/ckpt/${NAME}_s${step}.pt"
    if [ ! -f "$f" ]; then
        [ -f "$ck" ] || { say "missing checkpoint $ck"; exit 1; }
        say "evaluating step $step"
        "$PY" "$HERE/eval_classes.py" --size "$SIZE" --ckpt "$ck" --max_items "$N_ITEMS" --out "$f" \
            2>&1 | tee -a "$OUT/logs/${NAME}_eval.log"
    fi
    if [ -f "$f" ] && [ -f "$ck" ]; then
        rm -f -- "$ck"; say "removed $ck"
    fi
done
rm -f -- "$OUT/ckpt/${NAME}_latest.pt"
rmdir "$OUT/ckpt" 2>/dev/null || true
say "done: $(ls "$OUT/results" | grep -c "^${NAME}_") result files in $OUT/results"
