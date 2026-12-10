"""Download the pinned Qwen base models into the workspace Hugging Face cache."""
import os

from huggingface_hub import snapshot_download
from tqdm import tqdm

MODELS = [
    ("Qwen/Qwen2.5-1.5B", "8faed761d45a263340a0528343f099c05c9a4323"),
    ("Qwen/Qwen2.5-3B", "3aab1f1954e9cc14eb9509a215f9e5ca08227a9b"),
    ("Qwen/Qwen2.5-7B", "d149729398750b98c0af14eb82c78cfe92750796"),
]

for model, revision in tqdm(MODELS, desc="Downloading base models"):
    path = snapshot_download(repo_id=model, revision=revision, cache_dir=os.environ["RW_HF_CACHE"],
                             allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "*.tiktoken", "*.md"])
    print(f"Downloaded {model} at {revision}: {path}", flush=True)
