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
    for _ in range(30):
        req = urllib.request.Request(
            f"{host}/api/public/traces?name=ask&limit=5", headers={"Authorization": f"Basic {auth.decode()}"}
        )
        data = json.loads(urllib.request.urlopen(req, timeout=10).read())
        if data.get("data"):
            t = data["data"][0]
            print(f"Langfuse has {len(data['data'])} 'ask' trace(s); latest id {t['id']}")
            return 0
        time.sleep(5)
    print("No traces arrived in Langfuse")
    return 1


if __name__ == "__main__":
    sys.exit(main())
