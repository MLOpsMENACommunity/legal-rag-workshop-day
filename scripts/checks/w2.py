"""Workshop 2 checks, run by `make check`. Each prints one line; failures end with FIX:.

Never prints a secret: only key names and whether they are set.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import dotenv_values

ENV = {**dotenv_values(".env"), **os.environ}
API = os.environ.get("API_URL", "http://localhost:4000")
QDRANT = f"http://localhost:{ENV.get('QDRANT_PORT') or 6333}"
CITATION = re.compile(r"(?:article|المادة)\s*[:#]?\s*[0-9٠-٩]+", re.IGNORECASE)


def value(*keys: str) -> str:
    for key in keys:
        if (ENV.get(key) or "").strip():
            return ENV[key].strip()
    return ""


def http(url: str, body: dict | None = None, timeout: float = 30):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status, json.loads(response.read() or b"null")


def env() -> int:
    needed = {"LLM_API_KEY": ("LLM_API_KEY",), "LLM_BASE_URL": ("LLM_BASE_URL",),
              "LLM_MODEL": ("LLM_MODEL", "LLM_MODEL_NAME")}
    missing = [name for name, keys in needed.items() if not value(*keys)]
    if missing:
        print(f"FIX: set {', '.join(missing)} in .env (your provider's key, base URL and model)")
        return 1
    print("LLM_API_KEY, LLM_BASE_URL, LLM_MODEL are set (values not shown)")
    return 0


def llm() -> int:
    from openai import OpenAI

    base_url = os.environ.get("CHECK_LLM_BASE_URL") or value("LLM_BASE_URL") or None
    model = os.environ.get("CHECK_LLM_MODEL") or value("LLM_MODEL", "LLM_MODEL_NAME")
    client = OpenAI(base_url=base_url, api_key=value("LLM_API_KEY") or "EMPTY", timeout=30, max_retries=0)
    start = time.perf_counter()
    try:
        reply = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Reply with the single word: OK"}],
            max_tokens=16,
        )
    except Exception as exc:  # the class name says enough (auth, not found, timeout)
        print(f"FIX: the LLM call failed ({type(exc).__name__}): check LLM_API_KEY, LLM_BASE_URL "
              f"and LLM_MODEL in .env, then make check")
        return 1
    text = (reply.choices[0].message.content or "").strip().replace("\n", " ")[:30]
    print(f"{model} answered {text!r} in {time.perf_counter() - start:.1f}s")
    return 0


def models() -> int:
    from huggingface_hub import scan_cache_dir

    wanted = [value(k) for k in ("ENGLISH_EMBEDDING", "ARABIC_EMBEDDING", "RERANKER_MODEL")]
    try:
        cached = {r.repo_id: r.size_on_disk for r in scan_cache_dir().repos}
    except Exception:
        cached = {}
    missing = [m for m in wanted if m not in cached]
    if missing:
        print(f"FIX: models not downloaded: {', '.join(missing)}: make models")
        return 1
    print(f"3 models cached ({sum(cached[m] for m in wanted) / 1e9:.1f} GB)")
    return 0


def expected_points() -> int:
    """Same filter as IndexingStore.build_index: both texts at least 10 characters."""
    path = Path(value("ARTICLES_JSON") or "data/processed/articles.json")
    records = json.loads(path.read_text(encoding="utf-8"))
    return sum(
        len((r.get("text_en") or "").strip()) >= 10 and len((r.get("ar_text") or "").strip()) >= 10
        for r in records
    )


def qdrant() -> int:
    name = value("COLLECTION_NAME")
    try:
        _, body = http(f"{QDRANT}/collections/{name}", timeout=5)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            print(f"FIX: collection {name!r} does not exist: make index")
            return 1
        raise
    except OSError:
        print(f"FIX: Qdrant is not reachable on {QDRANT}: make up")
        return 1
    points, expected = body["result"].get("points_count") or 0, expected_points()
    if points != expected:
        print(f"FIX: collection {name!r} has {points} points, expected {expected}: make index")
        return 1
    print(f"collection {name!r}: {points}/{expected} points")
    return 0


def health() -> int:
    try:
        status, body = http(f"{API}/health", timeout=60)
    except urllib.error.HTTPError as exc:
        detail = json.loads(exc.read() or b"{}").get("detail", {})
        bad = [k for k, v in detail.get("checks", {}).items() if v == "unhealthy"]
        print(f"FIX: /health is {exc.code}, unhealthy: {', '.join(bad) or '?'} "
              "(qdrant: make index; vllm/llm: check the LLM settings in .env)")
        return 1
    except OSError:
        print(f"FIX: the API is not reachable on {API}: make up (log: logs/api.log)")
        return 1
    print(f"/health {status}: {body.get('checks')}")
    return 0


def ask() -> int:
    question = "ما هو سن الرشد؟"
    try:
        status, body = http(f"{API}/ask", {"question": question}, timeout=300)
    except (urllib.error.HTTPError, OSError) as exc:
        print(f"FIX: POST /ask failed ({exc}): make up, then see logs/api.log")
        return 1
    answer = body.get("answer") or ""
    if not CITATION.search(answer):
        print(f"FIX: /ask answered without an article citation: {answer[:80]!r}")
        return 1
    print(f"POST /ask {status}: answer with citation {CITATION.search(answer).group(0)!r}, "
          f"{len(body.get('sources') or [])} sources, {body.get('latency_ms')} ms")
    return 0


if __name__ == "__main__":
    checks = {f.__name__: f for f in (env, llm, models, qdrant, health, ask)}
    sys.exit(checks[sys.argv[1]]())
