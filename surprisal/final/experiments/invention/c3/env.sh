# Common job environment (sourced by every job script). Runs inside pytorch/pytorch CUDA image on C3.
set -uo pipefail
export ROOT=${ROOT:-/workspace}
export SYN_DEVICE=cuda
export PYTHONUNBUFFERED=1
export PYTHONPATH=$ROOT/surprisal/experiments/synthetic2:$ROOT/surprisal/experiments/synthetic:${PYTHONPATH:-}
export OUT=${C3_ARTIFACTS_DIR:-/artifacts}
mkdir -p $OUT/logs $OUT/results $OUT/ckpt
export CK=$OUT/ckpt
{ echo "== host"; date -u; nproc; free -g 2>/dev/null | head -2; nvidia-smi --query-gpu=name,memory.total --format=csv; python -V; } > $OUT/logs/host.txt 2>&1
command -v python >/dev/null || alias python=python3
python - <<'PY' >> $OUT/logs/host.txt 2>&1 || pip install --user --quiet pandas scipy >> $OUT/logs/host.txt 2>&1
import pandas, scipy, numpy, torch; print("deps ok", pandas.__version__, scipy.__version__, numpy.__version__, torch.__version__, torch.cuda.is_available())
PY
python -c "import pandas, scipy; print('deps ok after install')" >> $OUT/logs/host.txt 2>&1
