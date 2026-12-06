"""Send real traces to a running Langfuse and check they arrived (used by the Langfuse workflow)."""

from __future__ import annotations

import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from .rag import ask
from .tracing import ENABLED, flush

QUESTIONS = [
    "What is the limitation period for a damages claim from an unlawful act?",
    "ما هو سن الرشد؟",
]


def main() -> int:
    if not ENABLED:
        print("Set LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY and LANGFUSE_HOST first.")
        return 1
    for q in QUESTIONS:
        print(json.dumps(ask(q), ensure_ascii=False))
    flush()
    host = os.environ.get("LANGFUSE_HOST", "http://localhost:3000").rstrip("/")
    keys = f"{os.environ['LANGFUSE_PUBLIC_KEY']}:{os.environ['LANGFUSE_SECRET_KEY']}"
    auth = base64.b64encode(keys.encode())
    flt = json.dumps([{"type": "string", "column": "traceName", "operator": "=", "value": "ask"}])
    qs = urllib.parse.urlencode({"filter": flt, "fields": "core,basic,trace_context", "limit": 50})
    for _ in range(30):
        req = urllib.request.Request(
            f"{host}/api/public/v2/observations?{qs}", headers={"Authorization": f"Basic {auth.decode()}"}
        )
        try:
            data = json.loads(urllib.request.urlopen(req, timeout=10).read())
        except urllib.error.HTTPError as e:
            print(f"HTTP {e.code}: {e.read()[:300]!r}; retrying")
            time.sleep(5)
            continue
        rows = data.get("data", [])
        if rows:
            traces = {r.get("traceId") for r in rows}
            names = sorted({str(r.get("name")) for r in rows})
            print(f"Langfuse has {len(traces)} 'ask' trace(s) with observations: {names}")
            return 0
        time.sleep(5)
    print("No traces arrived in Langfuse")
    return 1


if __name__ == "__main__":
    sys.exit(main())
