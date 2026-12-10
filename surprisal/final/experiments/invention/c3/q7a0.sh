#!/bin/bash
# H200 job (PREREG Addendum D): Qwen2.5-7B, arm A0, split 0, model seed 0 (Addendum E). Evaluation in priority order
# 2000 (L2) then 500, 1000, 50, 100, 200 (window control). Progress is mirrored to stdout every 5 minutes.
mkdir -p /home/job/code && tar --no-same-owner -xJf /workspace/qcode7.tar.xz -C /home/job/code
export ROOT=/home/job/code HF_HOME=/home/job/.cache/huggingface PATH=$HOME/.local/bin:$PATH
OUT=${C3_ARTIFACTS_DIR:-/artifacts}; mkdir -p $OUT/logs
Q=$ROOT/surprisal/experiments/invention/qwen
{ echo "cgroup memory.max: $(cat /sys/fs/cgroup/memory.max 2>/dev/null || cat /sys/fs/cgroup/memory/memory.limit_in_bytes 2>/dev/null)"; nproc; free -g | head -2; df -h $HOME $OUT; nvidia-smi --query-gpu=name,memory.total --format=csv; } > $OUT/logs/pre.txt 2>&1
pip install --user --quiet "transformers==4.57.6" "huggingface-hub==0.36.2" "accelerate==1.2.1" pandas scipy >> $OUT/logs/pre.txt 2>&1
python /workspace/patch_qwen_gpu_mem.py $Q >> $OUT/logs/pre.txt 2>&1 || { echo PATCH FAILED; cat $OUT/logs/pre.txt; exit 1; }
# Attempt 1 was SIGKILLed while downloading the 7B shards (host memory, hf_xet backend). Plain HTTP, one file at a time,
# host memory logged every 10 s; abort if the download fails; training and evaluation then run offline.
export HF_HUB_DISABLE_XET=1 HF_HUB_ENABLE_HF_TRANSFER=0
( while sleep 10; do echo "[$(date -u +%T)] mem $(free -m | awk '/Mem/{print $3" MB used, "$7" MB avail"}')"; done ) >> $OUT/logs/mem.log 2>&1 &
MEMLOG=$!
python - >> $OUT/logs/pre.txt 2>&1 <<'PY' || { echo DOWNLOAD FAILED; grep -v WARNING $OUT/logs/pre.txt | tail -20; tail -20 $OUT/logs/mem.log; exit 1; }
from huggingface_hub import snapshot_download
print("downloaded", snapshot_download("Qwen/Qwen2.5-7B", revision="d149729398750b98c0af14eb82c78cfe92750796", max_workers=1), flush=True)
PY
grep -q "^downloaded" $OUT/logs/pre.txt || { echo DOWNLOAD INCOMPLETE; tail -20 $OUT/logs/mem.log; exit 1; }
export HF_HUB_OFFLINE=1
cat $OUT/logs/pre.txt | grep -v WARNING | tail -5; tail -3 $OUT/logs/mem.log
export QLANES="7B:A0:0" EVAL_ORDER="2000,500,1000,50,100,200"
bash $ROOT/surprisal/experiments/invention/c3/qwen_lanes.sh &
MAIN=$!
while kill -0 $MAIN 2>/dev/null; do
  sleep 300
  echo "=== $(date -u +%T) gpu $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader 2>/dev/null) ram $(free -g | awk '/Mem/{print $3"G used"}') disk $(df -h $OUT | awk 'NR==2{print $4" free"}')"
  grep -E "start|end" $OUT/logs/lanes.log 2>/dev/null | tail -3
  for f in $OUT/logs/Q*.out; do [ -f "$f" ] && echo "$(basename $f): $(tail -c 600 $f | tr '\r' '\n' | grep -v '^$' | tail -1 | cut -c1-400)"; done
done
wait $MAIN
kill $MEMLOG 2>/dev/null
ls -la $OUT/Q7B_A0_seed0/results
echo Q7_DONE
