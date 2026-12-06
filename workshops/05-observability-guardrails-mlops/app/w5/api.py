"""FastAPI service: /ask with rate limiting, /health."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .guardrails import TokenBucket
from .rag import ask, load_index
from .tracing import flush

app = FastAPI(title="Legal RAG · W5")
bucket = TokenBucket(capacity=10, refill_per_sec=1.0)


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


@app.get("/health")
def health() -> dict:
    docs, _ = load_index()
    return {"status": "ok", "articles": len(docs)}


@app.post("/ask")
def ask_endpoint(body: AskIn, request: Request):
    client = request.client.host if request.client else "anon"
    allowed, retry = bucket.allow(client)
    if not allowed:
        return JSONResponse(
            {"detail": "Too many requests"}, status_code=429, headers={"Retry-After": f"{retry:.0f}"}
        )
    result = ask(body.question)
    flush()
    return result
