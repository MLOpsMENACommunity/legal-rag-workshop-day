"""Download the embedding and reranker models named in .env, before the day.

    uv run --no-sync python scripts/warm_cache.py

Safe to rerun: files already in the Hugging Face cache are not downloaded again.
Uses HF_TOKEN from .env or the environment when it is set (avoids rate limits).

Downloads use plain HTTP, not hf_xet: xet runs parallel writers sized to the CPU
core count, and on 8 GB laptops under WSL that exhausted memory and killed the VM.
Set HF_HUB_DISABLE_XET=0 to use xet anyway.
"""

from __future__ import annotations

import os
import sys
import time

# Must be set before huggingface_hub is imported: it reads the variable at import.
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

from dotenv import dotenv_values  # noqa: E402
from huggingface_hub import scan_cache_dir, snapshot_download  # noqa: E402

MODEL_KEYS = ("ENGLISH_EMBEDDING", "ARABIC_EMBEDDING", "RERANKER_MODEL")


def cached_bytes(repo_id: str) -> int:
    try:
        repos = scan_cache_dir().repos
    except Exception:  # no cache directory yet
        return 0
    return sum(r.size_on_disk for r in repos if r.repo_id == repo_id)


def mb(n: int) -> str:
    return f"{n / 1e6:,.0f} MB"


def main() -> int:
    env = {**dotenv_values(".env"), **os.environ}
    token = (env.get("HF_TOKEN") or "").strip() or None
    models = [(env.get(k) or "").strip() for k in MODEL_KEYS]
    missing = [k for k, m in zip(MODEL_KEYS, models) if not m]
    if missing:
        print(f"set {', '.join(missing)} in .env (see .env.example)")
        return 1

    total_new = 0
    for model in dict.fromkeys(models):
        before = cached_bytes(model)
        start = time.perf_counter()
        print(f"{model}: ", end="", flush=True)
        snapshot_download(model, token=token)
        after = cached_bytes(model)
        total_new += max(after - before, 0)
        print(f"{mb(after)} in cache (+{mb(after - before)}, {time.perf_counter() - start:.0f}s)")
    print(f"models ready: {mb(total_new)} downloaded this run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
