"""A small concurrent load test against POST /ask.  make load N=40 C=8

Prints throughput and latency percentiles. Repeated questions hit the semantic cache,
so the questions rotate through a list; compare a cold and a warm run.
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = os.environ.get("API_URL", "http://localhost:4000") + "/ask"
QUESTIONS = [
    "ما هو سن الرشد؟",
    "What is the legal age of majority?",
    "متى ينعقد العقد؟",
    "What is a lease contract?",
    "ما هي مدة التقادم العادية للالتزام؟",
    "What does Article 147 of the Civil Code provide?",
    "ما هو عقد الوكالة؟",
    "When does property lose its public-domain status?",
]


def ask(i: int) -> tuple[float, bool]:
    body = json.dumps({"question": QUESTIONS[i % len(QUESTIONS)]}).encode()
    request = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            response.read()
        return time.perf_counter() - start, True
    except Exception:
        return time.perf_counter() - start, False


def main(n: int, concurrency: int) -> int:
    start = time.perf_counter()
    with ThreadPoolExecutor(concurrency) as pool:
        results = list(pool.map(ask, range(n)))
    wall = time.perf_counter() - start
    ok = sorted(t for t, good in results if good)
    if not ok:
        print("every request failed: make up, then make check")
        return 1
    q = statistics.quantiles(ok, n=100) if len(ok) > 1 else [ok[0]] * 99
    print(f"{n} requests, concurrency {concurrency}: {len(ok)} ok, {n - len(ok)} failed")
    print(f"throughput {len(ok) / wall:.2f} req/s · p50 {q[49]:.2f}s · p95 {q[94]:.2f}s · max {ok[-1]:.2f}s")
    return 0 if len(ok) == n else 1


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 40, int(sys.argv[2]) if len(sys.argv) > 2 else 8))
