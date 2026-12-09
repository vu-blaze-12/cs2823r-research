# Qwen job environment (sourced). pytorch/pytorch CUDA image + transformers from PyPI; models from Hugging Face.
set -uo pipefail
export ROOT=${ROOT:-/workspace}
export PYTHONUNBUFFERED=1 PT_DEVICE=cuda PYTHON=python
export OUT=${C3_ARTIFACTS_DIR:-/artifacts}
export HF_HOME=${HF_HOME:-/home/job/.cache/huggingface}
export PATH=$HOME/.local/bin:$PATH
mkdir -p $OUT/logs
{ echo "== host"; date -u; nproc; free -g | head -2; df -h $HOME /tmp $OUT 2>/dev/null; nvidia-smi --query-gpu=name,memory.total --format=csv; python -V; } > $OUT/logs/host.txt 2>&1
pip install --user --quiet "transformers==4.57.6" "huggingface-hub==0.36.2" "accelerate==1.2.1" pandas scipy >> $OUT/logs/host.txt 2>&1
python -c "import torch, transformers, pandas, scipy; print('deps ok', torch.__version__, transformers.__version__, torch.cuda.is_available())" >> $OUT/logs/host.txt 2>&1
Q=$ROOT/surprisal/experiments/invention/qwen
