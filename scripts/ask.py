"""Ask the running API one question:  make ask Q="ما هو سن الرشد؟" """

from __future__ import annotations

import json
import os
import sys
import urllib.request

url = os.environ.get("API_URL", "http://localhost:4000") + "/ask"
question = " ".join(sys.argv[1:]) or "ما هو سن الرشد؟"
request = urllib.request.Request(
    url,
    data=json.dumps({"question": question}).encode(),
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(request, timeout=300) as response:
    body = json.load(response)
print(body["answer"])
print(f"\n[{body.get('provider')} · {body.get('model')} · {body.get('latency_ms')} ms]")
