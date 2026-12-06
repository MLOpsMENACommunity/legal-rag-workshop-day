# Workshop 2 — Hybrid Retrieval & RAG API

**MLOps MENA Bootcamp · From PDF to Production — Arabic Legal RAG in One Day**
Presenter: Fady Attia · [Slides](https://claude.ai/artifact/BbPbJbKV2y9sobLcSyumry) · Opening slides: [AI Architecture Design](https://claude.ai/artifact/JwPnPDyYNrJcdyH3Yb7ApW)

> **This branch is Workshop 2.** It contains everything from Workshop 1, plus the RAG: embeddings, Qdrant, hybrid retrieval, reranker, LLM client, prompt and the `/ask` API. No evaluation, no cache, no observability yet.
> The code is taken from the reference implementation, [OmarFarghaly/ArabicLegalDocumentProject](https://github.com/OmarFarghaly/ArabicLegalDocumentProject), cut at the point this workshop needs.

## One branch per workshop

Each branch builds on the one before it. Start the day on `workshop-1-data` and switch branch at every checkpoint.

| Branch | Workshop | What the code contains |
|---|---|---|
| [`workshop-1-data`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-1-data) | W1 · Arabic Corpus Engineering | Parser, CLI, corpus `articles.json`, corpus tests |
| [`workshop-2-rag`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-2-rag) | W2 · Hybrid Retrieval & RAG API **← you are here** | + embeddings, Qdrant index, hybrid retrieval, reranker, LLM client, prompt, `/ask` API |
| [`workshop-3-evaluation`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-3-evaluation) | W3 · RAG Evaluation | + evaluation notebooks (retrieval and RAGAS answers) and result charts |
| [`workshop-4-serving`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-4-serving) | W4 · Serving & Performance Optimization | + semantic cache (Redis), Dockerfile, full `docker compose` with vLLM, indexer |
| [`workshop-5-observability`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-5-observability) | W5 · Observability, Guardrails & CI/CD | + Langfuse, guardrails, CI/CD/CT workflows (`w5/`, `.github/workflows/`) |

```bash
git fetch origin
git checkout workshop-2-rag
```

## Run this branch

Prerequisites: Git, [uv](https://docs.astral.sh/uv/), Python 3.13, Docker. Full machine setup: [`PREWORK.md`](PREWORK.md).

```bash
git checkout workshop-2-rag
cp .env.example .env            # set LLM_BASE_URL / LLM_API_KEY / LLM_MODEL_NAME for any OpenAI-compatible LLM
uv sync
docker compose up -d qdrant     # vector database only
uv run python -m src.vectordb.build_index   # dense + sparse index from articles.json
uv run uvicorn main:app --port 4000         # open http://localhost:4000/docs and try /ask
uv run pytest -q
```

---

## The workshop

*Dense + BM25 · RRF · reranking · citations*

**70 minutes · 11:30 – 12:40** · [Slides](https://claude.ai/artifact/BbPbJbKV2y9sobLcSyumry)

## Goal

From `articles.json` to a working endpoint: an Arabic question in, an answer plus **article numbers** a lawyer can verify out.

## Core idea

**Dense embeddings alone are not enough for Arabic legal text.** When someone asks about "Article 147" or a specific legal term, semantic search returns things that are *similar*, not the thing asked for. The fix is hybrid retrieval: dense + BM25, then fusion.

## Code we walk through

| File | What it teaches |
|------|-----------------|
| `src/vectordb/build_index.py` | Building the collection and payload |
| `src/retrieval/retrieval.py` | **The star file of this workshop** — hybrid + RRF |
| `src/reranker/` | Cross-encoder reranking after retrieval |
| `src/api/versions/v1/rag.py` | The full endpoint |
| `src/prompt_template/` | `build_llm_request` + `ensure_article_citations` |
| `src/utils/arabic_text.py` | `normalize_arabic_for_sparse` |

### Hybrid retrieval

```python
prefetch = [
    models.Prefetch(          # dense — meaning
        query=vector, using=lang,
        limit=retrieval_limit, score_threshold=score_threshold),
    models.Prefetch(          # sparse — exact terms
        query=models.Document(text=sparse_text, model="Qdrant/bm25"),
        using=f"bm25_{lang}", limit=retrieval_limit),
]
response = await self.client.query_points(
    collection_name=collection_name,
    prefetch=prefetch,
    query=models.FusionQuery(fusion=models.Fusion.RRF),
    limit=retrieval_reranked_limit, with_payload=True)
```

Three points to explain:

1. **Why one vector per language** (`using=lang`) instead of a single multilingual model
2. **Why BM25 needs its own normalization** (`normalize_arabic_for_sparse`) — sparse search treats diacritics and alef variants as different tokens
3. **RRF vs score fusion** — why ranks are safer than scores when fusing scorers on different scales

### Citation enforcement

```python
response.answer = ensure_article_citations(response.answer, reranked_payloads, lang)
```

The most important line in the endpoint. The LLM may give a correct answer and forget to cite, or cite an article it never saw. Enforcing citations after generation is what makes the system reviewable.

**Question for the room:** if the LLM cites an article that was not in the context, do we remove the citation, reject the whole answer, or return it with a warning? There is no single right answer — a five-minute discussion that sets up guardrails in W5.

### API contract

```http
POST /ask
{"question": "What are the conditions of a contract?"}

200
{
  "answer": "...",
  "sources": ["Egyptian Civil Code, Article 147", "..."]
}
```

The reference repo serves `/api/v1/rag/answer`; the handbook specifies `/ask`. We expose `/ask` to match the rubric, with the versioned path as an alias.

`sources` are article citations — **not chunk IDs, not page numbers**. That is the difference between a real system and a demo.

## Timeline

| Time | Activity |
|------|----------|
| 10 min | Chunk per article → embed → Qdrant collection |
| 15 min | **Hands-on:** dense search only. Ask about "Article 147" and inspect the results |
| 15 min | Add BM25 + RRF → same question → compare |
| **checkpoint** | Hybrid search works for everyone |
| 10 min | Reranker — why it is needed after fusion |
| 15 min | Prompt + citation enforcement + FastAPI `/ask` |
| 5 min | `/health` returns `documents_indexed: N`; Pydantic rejects empty questions (422) |

## The best moment of the day

After the checkpoint, everyone asks a legal question of their own in Arabic and watches the system return the correct article number. Give it three minutes — it is what people remember.

## Acceptance check

- [ ] The Qdrant collection holds every article with dense and BM25 vectors
- [ ] `/ask` answers an Arabic question and an English question
- [ ] `sources` contains article citations
- [ ] An empty question returns 422 with a readable message, not a stack trace
- [ ] `/health` reports how many documents are indexed

## Failure modes

- **Embedding models downloading in the room** → the network dies. PREWORK and the USB stick are the fix.
- **An English model used on Arabic text** without anyone noticing — results look plausible and are wrong. The perfect entry into W3.
- **langdetect misreads short questions** — the reference repo raises `ValueError` on unsupported languages. Discussion: error or fallback?

## Out of scope

Query rewriting, multi-hop retrieval, agentic RAG. They exist in the reference repo (`src/llm/query_rewriter.py`); point to them and move on.

