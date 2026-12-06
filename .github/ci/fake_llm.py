"""A tiny OpenAI-compatible server for CI, where there is no real LLM key.

It answers every chat completion by citing the first article it finds in the
"Legal context" of the prompt, which is enough to exercise /ask end to end.
Standard library only:  python3 .github/ci/fake_llm.py --port 9999
"""

from __future__ import annotations

import argparse
import json
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ARTICLE = re.compile(r'number="(\d+)"')
ARABIC = re.compile(r"[؀-ۿ]")


def reply(messages: list[dict]) -> str:
    user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    question = user.rsplit("Current question:", 1)[-1]
    numbers = ARTICLE.findall(user)
    if not numbers:
        return "OK"
    if ARABIC.search(question):
        return f"وفقاً للمادة {numbers[0]} من القانون المدني، هذا هو الحكم."
    return f"According to Article {numbers[0]} of the Civil Code, this is the rule."


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: dict) -> None:
        payload = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path.endswith("/models"):
            self._send({"object": "list", "data": [{"id": "fake-model", "object": "model"}]})
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        text = reply(body.get("messages", []))
        self._send({
            "id": "fake", "object": "chat.completion", "created": int(time.time()),
            "model": body.get("model", "fake-model"),
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": text}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        })

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=9999)
    args = parser.parse_args()
    ThreadingHTTPServer(("0.0.0.0", args.port), Handler).serve_forever()
