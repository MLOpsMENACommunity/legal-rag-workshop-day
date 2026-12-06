# Workshop 4 — Serving & Performance Optimization

**MLOps MENA Bootcamp · From PDF to Production — Arabic Legal RAG in One Day**
Presenter: Hossam Mohsen · [Slides](https://claude.ai/artifact/P7LZaFuAG6uNhMnrqF1hWV) · Opening slides: [AI Architecture Design](https://claude.ai/artifact/JwPnPDyYNrJcdyH3Yb7ApW)

> **This branch is Workshop 4.** It contains everything from Workshops 1–3, plus serving: the Redis semantic cache, the Dockerfile and the `docker compose` stack (CPU base, GPU override, optional vLLM).
> The code is taken from the reference implementation, [OmarFarghaly/ArabicLegalDocumentProject](https://github.com/OmarFarghaly/ArabicLegalDocumentProject), cut at the point this workshop needs.

## One branch per workshop

Each branch builds on the one before it. Start the day on `workshop-1-data` and switch branch at every checkpoint.

| Branch | Workshop | What the code contains |
|---|---|---|
| [`workshop-1-data`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-1-data) | W1 · Arabic Corpus Engineering | Parser, CLI, corpus `articles.json`, corpus tests |
| [`workshop-2-rag`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-2-rag) | W2 · Hybrid Retrieval & RAG API | + embeddings, Qdrant index, hybrid retrieval, reranker, LLM client, prompt, `/ask` API |
| [`workshop-3-evaluation`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-3-evaluation) | W3 · RAG Evaluation | + evaluation notebooks (retrieval and RAGAS answers) and result charts |
| [`workshop-4-serving`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-4-serving) | W4 · Serving & Performance Optimization **← you are here** | + semantic cache (Redis), Dockerfile, `docker compose` stack (CPU base, GPU and vLLM overrides), indexer |
| [`workshop-5-observability`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-5-observability) | W5 · Observability, Guardrails & CI/CD | + Langfuse, guardrails, CI/CD/CT workflows (`w5/`, `.github/workflows/`) |

```bash
git fetch origin
git checkout workshop-4-serving
```

## Run this branch

You need **Git**, **make**, **[uv](https://docs.astral.sh/uv/)** and **Docker (Compose v2)**. uv installs Python 3.13 for you, so you do not need a system Python. Linux and macOS work as they are; on Windows use **WSL 2**. First time on this machine? Follow [`PREWORK.md`](PREWORK.md).

```bash
git fetch origin && git checkout workshop-4-serving
make setup      # Python 3.13, dependencies, .env, models, Docker images (safe to run again)
# edit .env: LLM_BASE_URL, LLM_API_KEY, LLM_MODEL for any OpenAI-compatible API
make up         # start the stack for this branch
make index      # build the Qdrant index (pre-work: do it once at home)
make check      # every line green = ready
```

| Command | What it does |
|---|---|
| `make up` / `make down` | start / stop the full stack in Docker: Qdrant, Redis, indexer, backend (+ vLLM with `LLM=local`) |
| `make index` | restore the index snapshot or rebuild it (`FORCE=1`); `make up` does it first |
| `make ask Q="ما هو سن الرشد؟"` | ask the backend one question (`POST /ask`) |
| `make cache-demo` | ask the same question twice: the second answer comes from the semantic cache |
| `make load` | a small concurrent load test against `/ask` |
| `make eval-free` / `make eval` / `make gate` / `make mlflow` | the Workshop 3 evaluation, against this stack |
| `make test` | unit tests |
| `make help` | everything this branch can do |

**GPU or CPU.** `HW=auto` (the default) uses the GPU only when `nvidia-smi` works **and** Docker can use the GPU; otherwise CPU. Every `make setup` / `make up` prints the decision and the reason. Force it with `HW=cpu` or `HW=gpu`:

```bash
make setup HW=cpu        # small CPU torch wheels, even on a GPU machine
make up HW=gpu           # embeddings and reranker on the GPU
```

**Where the answer is generated.** `LLM=api` (the default) calls the OpenAI-compatible API in `.env`, GPU or not. `LLM=local` runs vLLM on your GPU and points the backend at it: `make up HW=gpu LLM=local` (needs a GPU with enough memory for the model; you get a warning if it is too small).

**`make check` is red?** Each red line ends with `FIX:` and the command that fixes it. Fix from the top, then run `make check` again. `make doctor` prints your OS, hardware and mode, Python, uv, Docker, disk and which `.env` keys are set (never their values): paste it in the workshop group if you are still stuck.

The API answers on `POST /ask` (and on the original path `POST /api/v1/rag/answer`) with `{"question": "..."}`. You do not need to clone the reference repo: its code is already in this branch.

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

