"""Workshop 4 checks, run by `make check`. Each prints one line; failures end with FIX:."""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.request

API = os.environ.get("API_URL", "http://localhost:4000")


def ask(question: str) -> tuple[dict, float]:
    request = urllib.request.Request(f"{API}/ask", data=json.dumps({"question": question}).encode(),
                                     headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    with urllib.request.urlopen(request, timeout=300) as response:
        body = json.load(response)
    return body, time.perf_counter() - start


def cache() -> int:
    """A repeated question must come back from the semantic cache.

    A cache hit returns the stored response verbatim, so latency_ms (measured by the LLM
    client on the first call) is identical, and the round trip is much faster.
    """
    question = f"ما هو سن الرشد؟ (cache check {int(time.time())})"
    try:
        first, t1 = ask(question)
        second, t2 = ask(question)
    except OSError as exc:
        print(f"FIX: POST /ask failed ({exc}): make up")
        return 1
    hit = second.get("answer") == first.get("answer") and second.get("latency_ms") == first.get("latency_ms")
    if not hit:
        print("FIX: the repeated question was not served from the cache: check CACHE_ENABLED=true "
              "and that redis is healthy (docker compose ps)")
        return 1
    print(f"repeated question served from the cache: {t1:.2f}s then {t2:.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit({"cache": cache}[sys.argv[1]]())
