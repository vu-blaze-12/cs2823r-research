"""Run a command only when one of N shared GPU slots is free.

Usage:  .venv/bin/python gpulock.py [--slots 2] -- <command> [args...]

Uses one flock-ed file per slot under surprisal/.locks/. The OS releases a lock
automatically if the process dies, so a crash never leaves a stale lock.

Why this exists: the previous session crashed the machine (24 GB unified memory)
with about 6 concurrent GPU jobs. Every GPU job (MLX or torch-MPS) must go
through this wrapper.

It also sets PYTORCH_MPS_HIGH_WATERMARK_RATIO so that a torch job that runs out
of memory raises an error instead of exhausting the system. MLX jobs should call
mx.set_memory_limit themselves; the budget is exported as GPU_MEM_GB.
"""
import fcntl, os, subprocess, sys, time

LOCKDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".locks")


def main():
    args = sys.argv[1:]
    slots = 3  # raised from 2 after measuring footprints: Qwen-1.5B MLX ~3GB, ChronoGPT bf16 ~4GB, synthetic <0.5GB
    if args[:1] == ["--slots"]:
        slots, args = int(args[1]), args[2:]
    if args[:1] == ["--"]:
        args = args[1:]
    if not args:
        sys.exit(__doc__)
    os.makedirs(LOCKDIR, exist_ok=True)
    waited = 0.0
    while True:
        for i in range(slots):
            f = open(os.path.join(LOCKDIR, f"slot{i}"), "a")  # "a": don't wipe the holder's label
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                f.close()
                continue
            f.truncate(0)
            f.write(f"{os.getpid()} {' '.join(args)}\n"); f.flush()
            env = dict(os.environ)  # caller-set values win; defaults cap a torch job at ~10.7 GB
            env.setdefault("PYTORCH_MPS_HIGH_WATERMARK_RATIO", "0.6")
            env.setdefault("PYTORCH_MPS_LOW_WATERMARK_RATIO", "0.5")
            env.setdefault("GPU_MEM_GB", "8")
            print(f"[gpulock] slot{i} acquired after {waited:.0f}s: {' '.join(args)}", file=sys.stderr, flush=True)
            # keep macOS from idle-sleeping mid-job (overnight runs stalled for ~1 h without this)
            cmd = (["caffeinate", "-i", "-s"] + args) if sys.platform == "darwin" else args
            rc = subprocess.call(cmd, env=env)
            sys.exit(rc)
        time.sleep(5); waited += 5


if __name__ == "__main__":
    main()
