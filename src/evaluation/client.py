"""How the evaluator talks to the RAG system built in Workshop 2.

The evaluator never imports retrieval or prompt code. It only needs one call:
question in -> answer + the contexts that were actually used.

The API (POST /ask, alias of POST /api/v1/rag/answer) returns an `LLMResponse`:

    {"answer": "...", "sources": ["<article number=\"147\" status=\"in force\">...</article>", ...],
     "provider": "...", "model": "...", "latency_ms": 1234, "usage": {...}}

`sources` are the articles the generator saw, in rank order after reranking, formatted by
`src.prompt_template.format_article`. They are turned back into numbered contexts here.
"""
from __future__ import annotations

import re
from typing import Protocol

import httpx
from pydantic import BaseModel

ARTICLE_BLOCK = re.compile(r'<article number="(\d+)"[^>]*>(.*?)</article>', re.DOTALL)


class Context(BaseModel):
    article_number: int
    text: str
    score: float | None = None


class RagResult(BaseModel):
    answer: str
    contexts: list[Context]          # in rank order, after reranking
    sources: list[str] = []          # what the API returned, unparsed


def contexts_from_sources(sources: list[str]) -> list[Context]:
    """'<article number="147" ...>body</article>' -> Context(147, body). Unknown formats are skipped."""
    contexts = []
    for source in sources:
        match = ARTICLE_BLOCK.search(source)
        if match:
            contexts.append(Context(article_number=int(match.group(1)), text=match.group(2).strip()))
    return contexts


class RagClient(Protocol):
    async def ask(self, question: str) -> RagResult: ...


class HttpRagClient:
    """Calls POST /ask with {"question": ...} and reads the contexts from `sources`."""

    def __init__(self, base_url: str, path: str = "/ask", timeout: float = 300.0):
        self._http = httpx.AsyncClient(base_url=base_url, timeout=timeout)
        self._path = path

    async def ask(self, question: str) -> RagResult:
        response = await self._http.post(self._path, json={"question": question})
        response.raise_for_status()
        body = response.json()
        sources = body.get("sources") or []
        return RagResult(answer=body.get("answer") or "", contexts=contexts_from_sources(sources),
                         sources=sources)

    async def aclose(self) -> None:
        await self._http.aclose()
