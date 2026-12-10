"""Sweep driver: download vintages ahead (network only), score in batches under the shared GPU lock.

- Fetcher thread keeps at most MAX_AHEAD complete weight files on disk (7.4 GB each).
- Main loop: whenever >=1 downloaded vintage is unscored, ONE gpulock-wrapped process scores all of them
  sequentially (one GPU job of ours at a time) and deletes each weights file after a successful score.
- The PROMPT_YEAR vintage additionally runs the E8 prompted-cutoff conditions (own batch).
- After all vintages: the Qwen prompted-cutoff run (also via gpulock).
usage: python pipeline.py 2016 2005 ...
"""
import os, shutil, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PY = os.path.join(ROOT, ".venv", "bin", "python")
LOCK = [PY, os.path.join(ROOT, "gpulock.py"), "--"]
W = os.path.join(HERE, "weights")
RAW = os.path.join(HERE, "results", "raw")
PROMPT_YEAR = "2024"
MAX_AHEAD = 2          # max weight files on disk, counting .part (coordinator rule)
MIN_FREE_AFTER_GB = 20  # only start a download if >= 20 GB stays free after it
VINTAGE_GB = 3.2       # bf16 safetensors written by stream_fetch.py (fp32 .bin would be 7.4)


def wpath(y):
    return os.path.join(W, f"chrono-gpt-v1-{y}.safetensors")


def scored(y):
    ok = os.path.exists(os.path.join(RAW, f"v{y}.jsonl"))
    return ok and (y != PROMPT_YEAR or os.path.exists(os.path.join(RAW, f"p{y}.jsonl")))


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def fetcher(years):
    for y in years:
        if scored(y):
            continue
        while True:
            on_disk = [f for f in os.listdir(W) if f.endswith((".bin", ".safetensors", ".part"))]
            own_part = f"chrono-gpt-v1-{y}.safetensors.part" in on_disk   # resuming our own partial file is fine
            free_gb = shutil.disk_usage(W).free / 2**30
            if (len(on_disk) - own_part < MAX_AHEAD) and free_gb - VINTAGE_GB >= MIN_FREE_AFTER_GB:
                break
            if scored(y):
                break
            time.sleep(10)
        if scored(y):      # may have been scored while we waited
            continue
        for attempt in range(3):
            if subprocess.call([PY, os.path.join(HERE, "stream_fetch.py"), y]) == 0 and os.path.exists(wpath(y)):
                log(f"[fetch] {y} ok")
                break
            log(f"[fetch] {y} attempt {attempt} failed")
            time.sleep(10)


def main(years):
    os.makedirs(W, exist_ok=True)
    th = threading.Thread(target=fetcher, args=(years,), daemon=True)
    th.start()
    fails = {}
    while True:
        todo = [y for y in years if not scored(y) and fails.get(y, 0) < 2]
        if not todo:
            break
        ready = [y for y in todo if os.path.exists(wpath(y))]
        # queue for the lock only once a decent batch is on disk (or nothing more will come)
        need = min(MAX_AHEAD, len(todo))
        downloading = any(f.endswith(".part") for f in os.listdir(W))
        if len(ready) < need and (th.is_alive() or not ready) and (downloading or not ready):
            if not th.is_alive() and not ready:
                log("fetcher finished but some vintages are missing:", todo)
                break
            time.sleep(10)
            continue
        # never run two GPU jobs of ours at once (e.g. an orphaned scorer from an earlier driver)
        if subprocess.call(["pgrep", "-f", "chrono/(score|validate_stream).py"], stdout=subprocess.DEVNULL) == 0:
            time.sleep(10)
            continue
        log("[score] worker; ready now:", ready)
        cmd = LOCK + [PY, os.path.join(HERE, "score.py"), "--worker", ",".join(todo), "--prompt_year", PROMPT_YEAR]
        rc = subprocess.call(cmd, cwd=HERE)
        for y in ready:
            if not scored(y):
                fails[y] = fails.get(y, 0) + 1
                log(f"[score] {y} FAILED (rc={rc}, attempt {fails[y]})")
    log("VINTAGES DONE; missing:", [y for y in years if not scored(y)])
    if not os.path.exists(os.path.join(RAW, "q2024.jsonl")):
        rc = subprocess.call(LOCK + [PY, os.path.join(HERE, "score_qwen_prompted.py")], cwd=HERE)
        log("[qwen] rc", rc)
    log("ALL DONE")


if __name__ == "__main__":
    main(sys.argv[1:])
