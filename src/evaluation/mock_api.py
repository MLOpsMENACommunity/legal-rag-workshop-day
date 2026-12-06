"""A fake RAG API with realistic, deliberate mistakes. Standard library only.

Same contract as the real API: POST /ask (or /api/v1/rag/answer) with {"question": ...}
returns an LLMResponse whose `sources` are the formatted articles. Use it to rehearse the
workshop, or to run the evaluator when the real API is not up:

    python -m src.evaluation.mock_api --port 8001 &
    python -m src.evaluation run --api http://localhost:8001 --skip-ragas --run-name mock

It only knows the questions of the seed golden set. The mistakes the evaluator should catch:
  q003  retrieval miss: never returns Article 163 (hit@k drops)
  q005  Arabic only: the Arabic question retrieves the wrong article (bilingual gap)
  q006  incomplete: finds 148 but not 147 (context recall drops, still "faithful")
  q007  ignores the repeal and invents a rule (repeal_flagged + faithfulness drop)
  q008  phantom citation: cites Article 375, which it never retrieved
"""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SEED = Path(__file__).resolve().parents[2] / "evaluation" / "golden" / "golden_set.seed.jsonl"
GOLDEN = {json.loads(line)["question"]: json.loads(line)
          for line in SEED.read_text(encoding="utf-8").splitlines() if line.strip()}
FILLER = [12, 90, 151, 176, 420, 559, 375, 88, 100, 200]
TOP_K = 10


def article(number: int) -> str:
    """The shape src.prompt_template.format_article produces."""
    return f'<article number="{number}" status="in force">\nEnglish: [text of article {number}]\n</article>'


def answer_for(item: dict) -> dict:
    qid, gold, ref = item["id"], list(item["gold_articles"]), item["reference_answer"]
    retrieved, answer = gold + FILLER, ref
    if qid.startswith("q003"):
        retrieved = FILLER
    if qid == "q005-ar":
        retrieved = [45, 46] + FILLER
        answer = "سن الرشد هي ثماني عشرة سنة (المادة 45)."
    if qid.startswith("q006"):
        retrieved = [148] + FILLER
        answer = ref.split(". ")[0] + "."
    if qid.startswith("q007"):
        answer = ("تنظم المادة 60 إجراءات تأسيس الجمعيات." if item["language"] == "ar"
                  else "Article 60 regulates how associations are founded.")
    if qid.startswith("q008"):
        answer = ref + (" (والمادة 375)" if item["language"] == "ar" else " (see also Article 375)")
        retrieved = [374] + [a for a in FILLER if a != 375]
    if item["type"] == "out_of_scope":
        retrieved = FILLER
    sources = [article(a) for a in list(dict.fromkeys(retrieved))[:TOP_K]]
    return {"answer": answer, "sources": sources, "provider": "mock", "model": "mock",
            "latency_ms": 5, "usage": None}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        item = GOLDEN.get(body.get("question", ""))
        if self.path not in ("/ask", "/api/v1/rag/answer") or item is None:
            self.send_response(404)
            self.end_headers()
            return
        payload = json.dumps(answer_for(item), ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args()
    print(f"mock RAG API on http://localhost:{args.port}/ask", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
