# Workshop 4 — Serving & Performance Optimization

**MLOps MENA Bootcamp · From PDF to Production — Arabic Legal RAG in One Day**
Presenter: Hossam Mohsen · [Slides](https://claude.ai/artifact/P7LZaFuAG6uNhMnrqF1hWV) · Opening slides: [AI Architecture Design](https://claude.ai/artifact/JwPnPDyYNrJcdyH3Yb7ApW)

> **This branch is Workshop 4.** It contains everything from Workshops 1–3, plus serving: the Redis semantic cache, the Dockerfile and the full `docker compose` stack with vLLM.
> The code is taken from the reference implementation, [OmarFarghaly/ArabicLegalDocumentProject](https://github.com/OmarFarghaly/ArabicLegalDocumentProject), cut at the point this workshop needs.

## One branch per workshop

Each branch builds on the one before it. Start the day on `workshop-1-data` and switch branch at every checkpoint.

| Branch | Workshop | What the code contains |
|---|---|---|
| [`workshop-1-data`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-1-data) | W1 · Arabic Corpus Engineering | Parser, CLI, corpus `articles.json`, corpus tests |
| [`workshop-2-rag`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-2-rag) | W2 · Hybrid Retrieval & RAG API | + embeddings, Qdrant index, hybrid retrieval, reranker, LLM client, prompt, `/ask` API |
| [`workshop-3-evaluation`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-3-evaluation) | W3 · RAG Evaluation | + evaluation notebooks (retrieval and RAGAS answers) and result charts |
| [`workshop-4-serving`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-4-serving) | W4 · Serving & Performance Optimization **← you are here** | + semantic cache (Redis), Dockerfile, full `docker compose` with vLLM, indexer |
| [`workshop-5-observability`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-5-observability) | W5 · Observability, Guardrails & CI/CD | + Langfuse, guardrails, CI/CD/CT workflows (`w5/`, `.github/workflows/`) |

```bash
git fetch origin
git checkout workshop-4-serving
```

## Run this branch

Prerequisites: Git, [uv](https://docs.astral.sh/uv/), Python 3.13, Docker. Full machine setup: [`PREWORK.md`](PREWORK.md).

```bash
git checkout workshop-4-serving
cp .env.example .env            # HF_TOKEN optional
docker compose up --build -d    # qdrant, indexer, redis, vllm (GPU), backend
docker compose logs -f indexer backend
# http://localhost:4000/docs
```
Full serving notes from the reference repo: [`SERVING.md`](SERVING.md). No GPU? Run `qdrant` and `redis` only and point `LLM_BASE_URL` at an API.

---

## The workshop

*Docker Compose · load testing · caching*

**60 minutes · 14:25 – 15:25** · [Slides](https://claude.ai/artifact/P7LZaFuAG6uNhMnrqF1hWV)

## Goal

The system becomes a service someone else can run in three commands, and we know at how many users it breaks.

## Core idea

In RAG, latency is not one number — it is a chain: embed → retrieve → rerank → generate. **The bottleneck is not always the LLM**, and you only find it by measuring.

## Code we walk through

| File | What it teaches |
|------|-----------------|
| `docker-compose.yaml` | Real service dependencies and healthchecks |
| `docker/index_if_changed.py` | Why indexing must be idempotent |
| `src/cache/` | Semantic cache — the cheapest optimization in RAG |
| `Dockerfile` | Multi-stage, non-root |

### Two teaching points in the compose file

```yaml
depends_on:
  indexer:
    condition: service_completed_successfully   # not service_started
```

The difference between `service_started` and `service_completed_successfully` is the difference between a service answering from an empty index and one that waits for indexing to finish.

Also the Qdrant healthcheck: bash opens a TCP socket by hand (`exec 3<>/dev/tcp/...`) because the image has no curl. Worth a minute.

### The change we make

The original compose file contains:

```yaml
vllm:
  runtime: nvidia
  gpus: all
```

**Impossible in the room.** We remove this service and point `LLM_BASE_URL` at an external API.

This is itself the best lesson of the workshop: **the LLM must sit behind an interface.** Code hard-wired to vLLM cannot be switched. The reference repo does this right — `src/llm/base.py` + `factory.py` + `vllm_client.py`.

## Optimization — in the right order

People jump straight to quantization: the most expensive option with the least certain return. The sensible order:

| # | Change | Cost | Return |
|---|--------|------|--------|
| 1 | **Semantic cache** | An hour | Large — legal questions repeat a lot |
| 2 | **Lower top_k** | Five minutes | Large — less context, fewer tokens, faster and cheaper |
| 3 | **Smaller reranker** | An hour | Moderate |
| 4 | **AWQ 4-bit** | A day + a GPU | Moderate — with a risk to faithfulness |

1 and 2 are hands-on. 4 is an on-screen demo with numbers prepared in advance.

**The rule to land:** every optimization is measured with **RAGAS before/after**, not latency alone. A faster system that hallucinates more is not an improvement.

## Timeline

| Time | Activity |
|------|----------|
| 10 min | `docker compose up` — dependency graph and healthchecks |
| 10 min | Streaming `/ask` — why perceived latency matters more than total |
| 15 min | **Hands-on:** Locust at 10 then 50 users → record p95 |
| **checkpoint** | Everyone has a p95 number |
| 10 min | Enable the semantic cache → same Locust run → compare |
| 10 min | Cost model: dollars per 1,000 questions, before and after |
| 5 min | Demo: AWQ 4-bit and its numbers |

## Acceptance check

- [ ] `docker compose up` runs the service on a colleague's laptop
- [ ] README with three commands
- [ ] Locust report in `reports/` with p95 recorded
- [ ] The cache works — a repeated question is clearly faster
- [ ] Cost per 1,000 questions calculated

## Failure modes

- **Locust burns the API quota.** Use a mock LLM or cached responses — the load test measures the serving layer, not the LLM.
- **The cache returns an answer for a different question.** A real problem: the similarity threshold is sensitive. Questions about Article 147 and Article 148 are very close semantically. **The best discussion of this workshop.**
- **Docker build takes 10 minutes.** It must be done in PREWORK.

## Out of scope

vLLM internals (KV cache, preemption, continuous batching), canary rollouts, distillation, Kubernetes.

