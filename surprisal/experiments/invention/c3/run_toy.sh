#!/bin/bash
# One toy run (train 12k steps, then class evaluation of every checkpoint, gate + main evaluation at 12k).
#   run_toy.sh ARM SPLIT [STEPS] [SAVE_AT]
ARM=$1; SP=$2; STEPS=${3:-12000}; SAVE=${4:-500,1000,2000,4000,8000}
MS=${MS:-0}                                   # model seed (Addendum B replication uses MS=1)
NAME=${ARM}_sp${SP}; [ "$MS" != 0 ] && NAME=${NAME}_ms${MS}
S2=$ROOT/surprisal/experiments/synthetic2; INV=$ROOT/surprisal/experiments/invention
cd $S2
t0=$(date +%s)
python train2.py --name $NAME --version v2debut --arm $ARM --split_seed $SP --steps $STEPS --save_at $SAVE --seed $MS \
  --ckdir $CK --logdir $OUT/logs > $OUT/logs/${NAME}_train.out 2>&1 || { echo "TRAIN FAIL $NAME"; exit 1; }
t1=$(date +%s)
for st in ${SAVE//,/ } final; do
  if [ $st = final ]; then f=$CK/$NAME.pt; tag=s$STEPS; g=--gate; else f=$CK/${NAME}_s$st.pt; tag=s$st; g=; fi
  python $INV/eval_inv.py --ckpt $f --out $OUT/results/${NAME}_${tag}_classes.csv $g >> $OUT/logs/${NAME}_eval.out 2>&1 || echo "EVAL FAIL $NAME $tag"
done
t2=$(date +%s)
python evaluate2.py --ckpt $CK/$NAME.pt --types base,comb,gap --out_dir $OUT/results >> $OUT/logs/${NAME}_eval2.out 2>&1 || echo "EVAL2 FAIL $NAME"
t3=$(date +%s)
echo "{\"run\":\"$NAME\",\"train_s\":$((t1-t0)),\"classeval_s\":$((t2-t1)),\"mainEval_s\":$((t3-t2))}" >> $OUT/logs/timing.jsonl
