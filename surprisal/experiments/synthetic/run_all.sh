#!/bin/bash
# Reproduce everything (sequential; one GPU job at a time via the shared slot lock):
#     bash run_all.sh && ../../.venv/bin/python analyze.py
# Training resumes from ckpt/<name>_latest.pt and is skipped if ckpt/<name>.pt exists;
# evaluations are skipped if their output exists.
set -e
cd "$(dirname "$0")"
PY=../../.venv/bin/python
export PYTORCH_MPS_LOW_WATERMARK_RATIO=0.3   # gpulock sets HIGH=0.45, which must exceed LOW
G() { $PY ../../gpulock.py -- "$@"; }
ev() { local out=$1; shift; [ -f "results/$out" ] || G $PY "$@"; }

# E1 + E4 + subgoals: main model M (3.5M params)
G $PY train.py --name M --d 256 --layers 4 --heads 8 --steps 12000 --save_at 1500,4000
ev M_pairs.csv evaluate.py --ckpt ckpt/M.pt

# E2 macro world.  Three versions (RESULTS.md section 7):
#   v1 "m Y" (implicit two-hop, 12 known concepts)  -> failed: forced new definitions never executed
#   v2 "m Z Y" (XM2, 18 known)                       -> inverse scaling seen, but the use-a-definition gate failed
#   v3 "m r_x Z r_y Y" (XM3, 18 known)               -> main run
G $PY train.py --world macro --explicit_mid --n_known 18 --name XM2 --d 256 --layers 4 --heads 8 --steps 12000 \
    --save_at 250,500,1000,2000,3000,4000,6000,8000,10000 --eval_every 2000   # stopped at 6.75k steps in our run
for s in 250 1000 2000 4000 6000; do ev XM2_s${s}_macro_items.csv evaluate_macro.py --ckpt ckpt/XM2_s$s.pt --N 512 --N_strat 64 \
    $( [ $s = 4000 ] && echo --matrix ); done
G $PY train.py --world macro --full_explicit --n_known 18 --name XM3 --d 256 --layers 4 --heads 8 --steps 12000 \
    --save_at 250,500,1000,2000,3000,4000,6000,8000,10000 --eval_every 2000 --ckpt_every 500
$PY diagnose_macro.py ckpt/XM3_s2000.pt; $PY diagnose_macro.py ckpt/XM3_s4000.pt   # acceptance gate
for s in 250 1000 2000 4000 6000 8000 10000; do [ -f ckpt/XM3_s$s.pt ] || continue
    ev XM3_s${s}_macro_items.csv evaluate_macro.py --ckpt ckpt/XM3_s$s.pt --N 512 --N_strat 64 \
    $( [ $s = 4000 ] && echo "--matrix --N_hint 128" ); done
[ -f ckpt/XM3.pt ] && ev XM3_macro_items.csv evaluate_macro.py --ckpt ckpt/XM3.pt --N 512 --N_strat 64 --matrix --N_hint 128

# E3: scale (S 0.7M, L 10.7M) and training steps of M
# (M snapshots at 6000/8000/10000 were copied from ckpt/M_latest.pt during training; to regenerate them
#  from scratch add 6000,8000,10000 to M's --save_at above)
G $PY train.py --name S --d 128 --layers 3 --heads 4 --steps 12000
ev S_pairs.csv evaluate.py --ckpt ckpt/S.pt --no_hints --no_subgoal
for s in 1500 4000 6000 8000 10000; do [ -f ckpt/M_s$s.pt ] || continue; ev M_s${s}_exact.csv evaluate.py --ckpt ckpt/M_s$s.pt --exact_only; done
G $PY train.py --name L --d 384 --layers 6 --heads 8 --steps 12000 --lr 6e-4
ev L_pairs.csv evaluate.py --ckpt ckpt/L.pt --no_hints --no_subgoal
# E1/E4 in a harder world: sparse, shallow literature (10% of pairs at distance <= 3)
G $PY train.py --name H --d 256 --layers 4 --heads 8 --steps 12000 --k_train 3 --p_train 0.1 --save_at 1500,4000
ev H_pairs.csv evaluate.py --ckpt ckpt/H.pt
echo ALL DONE
