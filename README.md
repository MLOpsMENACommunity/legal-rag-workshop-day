# From PDF to Production — Arabic Legal RAG in One Day

**MLOps MENA Community** · Full-day offline workshop · 10:00 → 17:00

📊 Opening slides: [Opening & AI Architecture Design](https://claude.ai/artifact/JwPnPDyYNrJcdyH3Yb7ApW)

In one day we build a RAG system over the **Egyptian Civil Code** — from the raw bilingual PDF to an observed, evaluated service protected by a CI quality gate.

The project is `Project 2 — LLM / RAG · Arabic Legal Document Q&A` from the MLOps Practitioner Handbook, split into five workshops.

---

## One branch per workshop

The code lives in branches, one per workshop. Each branch builds on the one before it, with the code taken from the reference implementation ([OmarFarghaly/ArabicLegalDocumentProject](https://github.com/OmarFarghaly/ArabicLegalDocumentProject)) and cut at the point that workshop needs. Each branch's README is that workshop's guide.

| Branch | Workshop | What the code contains |
|---|---|---|
| [`workshop-1-data`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-1-data) | W1 · Arabic Corpus Engineering | Parser, CLI, corpus `articles.json`, corpus tests |
| [`workshop-2-rag`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-2-rag) | W2 · Hybrid Retrieval & RAG API | + embeddings, Qdrant index, hybrid retrieval, reranker, LLM client, prompt, `/ask` API |
| [`workshop-3-evaluation`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-3-evaluation) | W3 · RAG Evaluation | + evaluation notebooks and result charts |
| [`workshop-4-serving`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-4-serving) | W4 · Serving & Performance | + semantic cache (Redis), Dockerfile, full `docker compose` with vLLM |
| [`workshop-5-observability`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-5-observability) | W5 · Observability, Guardrails & CI/CD | + Langfuse, guardrails, CI/CD/CT workflows |

```bash
git clone -b workshop-1-data https://github.com/MLOpsMENACommunity/legal-rag-workshop-day.git
cd legal-rag-workshop-day
git checkout workshop-2-rag   # at each checkpoint, move to the next branch
```

---

## Repositories you need

| Repository | What it is |
|---|---|
| **This repo** — [MLOpsMENACommunity/legal-rag-workshop-day](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day) | Workshop guides, agenda, slides links |
| **The code** — [OmarFarghaly/ArabicLegalDocumentProject](https://github.com/OmarFarghaly/ArabicLegalDocumentProject) | The reference implementation every workshop builds on (parser, hybrid retrieval, RAG API, cache, evaluation data) |

---

## Setup — do all of this before the day

> ⚠️ Setup takes about two hours if you leave it for the day. Do it at home, on your own connection.

### 0. What you need installed

| Tool | Version | Check |
|---|---|---|
| Git | any recent | `git --version` |
| Docker + Compose | Docker 24+, Compose v2 | `docker --version` · `docker compose version` |
| Python | **3.13** (the code repo requires `>=3.13`) | `python --version` |
| uv | latest | `uv --version` |

```bash
# install uv (macOS / Linux / WSL)
curl -LsSf https://astral.sh/uv/install.sh | sh
```

On Windows use **WSL 2**. You also need a **GitHub account**.

### 1. Clone both repositories

```bash
git clone https://github.com/MLOpsMENACommunity/legal-rag-workshop-day.git
git clone https://github.com/OmarFarghaly/ArabicLegalDocumentProject.git
cd ArabicLegalDocumentProject
```

### 2. Download the Arabic legal PDF (the Egyptian Civil Code)

The raw PDF is **not** in either repository: in the code repo it is only a DVC pointer (`data/raw/civil_code_1948.pdf.dvc`) with no public remote, so `dvc pull` will not work.

1. Open the **MLOps Practitioner — Mini Projects and Final Project Handbook**:
   👉 https://drive.google.com/file/d/1NTXz0iNCPitlRezNLLqeDms8SVUZ8MGW/view
2. Go to **Project 2 — LLM / RAG · Arabic Legal Document Q&A** and download the Egyptian Civil Code PDF from there.
3. Save it in the code repo as:

```text
ArabicLegalDocumentProject/data/raw/civil_code_1948.pdf
```

> Can't get the PDF? The parsed corpus is already in the repo at `data/processed/articles.json`, so you can still follow Workshops 2–5. You need the PDF for Workshop 1.

### 3. Create your `.env`

```bash
cp .env.example .env
```

Then edit `.env`:

```dotenv
# point the parser at the PDF you downloaded
RAW_PDF=data/raw/civil_code_1948.pdf

# Hugging Face token (optional, avoids download rate limits)
HF_TOKEN=hf_...

# API-based LLM — we do not run vLLM in the room (no GPUs)
LLM_API_KEY=...
LLM_BASE_URL=...
LLM_MODEL=...
```

A shared workshop key will be provided if you do not have one, but your own key is better (rate limits). **Never commit `.env`.**

### 4. Install the Python dependencies

```bash
uv sync
```

### 5. Download the models in advance

The embedding and reranker models are downloaded on first use. If 30 people download them on the venue Wi-Fi, nobody will. Download them now:

```bash
uv run python -c "
from huggingface_hub import snapshot_download
for m in ['Qwen/Qwen3-Embedding-0.6B',
          'Omartificial-Intelligence-Space/Arabic-Triplet-Matryoshka-V2',
          'Qwen/Qwen3-Reranker-0.6B']:
    print('downloading', m); snapshot_download(m)
"
```

### 6. Pull the Docker images

```bash
docker pull qdrant/qdrant
docker pull redis/redis-stack-server:latest
docker pull langfuse/langfuse:2      # Workshop 5
docker pull postgres:16-alpine       # Workshop 5 (Langfuse database)
```

### 7. Check that everything works

```bash
# Python side
uv run python -c "import fitz, qdrant_client, sentence_transformers, fastapi; print('python OK')"

# the PDF is where the parser expects it
ls -lh data/raw/civil_code_1948.pdf

# infrastructure
docker compose up -d qdrant redis
docker compose ps          # both should be "running"
docker compose down
```

All green? You are ready. ✅

### 8. On the day: pairs and one repo per pair

- Enas will put you in **pairs**. You and your partner finish the project together.
- Each pair creates **one GitHub repository** (fork the code repo or push your clone to a new repo) and adds the partner as a collaborator.
- Each person owns a part of the system. Work on a **branch**, open a **pull request**, and your partner **reviews** it. Merge only what passes the checks.

### Stuck?

Ask **Claude or ChatGPT first** and try to solve it yourself — that is a skill in its own right. Still stuck after that? Enas and Aya will go round the room and help.

---

## The five workshops

| # | Workshop | Focus | Duration | Slides | Deliverable |
|---|----------|-------|----------|--------|-------------|
| 1 | [**Arabic Corpus Engineering**](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-1-data) | PDF parsing · normalization · validation | 70 min | [deck](https://claude.ai/artifact/R2Mcwur69puABdJoYSSdXQ) | `articles.json` — one validated record per article |
| 2 | [**Hybrid Retrieval & RAG API**](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-2-rag) | Dense + BM25 · RRF · reranking · citations | 70 min | [deck](https://claude.ai/artifact/BbPbJbKV2y9sobLcSyumry) | `/ask` returns an answer plus article citations |
| 3 | [**RAG Evaluation**](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-3-evaluation) | RAGAS · golden sets · MLflow experiments | 60 min | [deck](https://claude.ai/artifact/PYnKQ9vs7zX3EQQZEkNzZj) | RAGAS scores on a golden set + MLflow runs |
| 4 | [**Serving & Performance Optimization**](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-4-serving) | Docker Compose · load testing · caching | 60 min | [deck](https://claude.ai/artifact/P7LZaFuAG6uNhMnrqF1hWV) | `docker compose up` + measured p95 |
| 5 | [**Observability, Guardrails & CI/CD**](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-5-observability) | Langfuse · injection defence · quality gates | 65 min | [deck](https://claude.ai/artifact/B6v8TmYNqgmMyWjSW34UAe) | Langfuse traces + guardrails + CI gate |

Minute-by-minute timing is in [AGENDA.md](AGENDA.md). Setup is in the [Setup](#setup--do-all-of-this-before-the-day) section above.

---

## Evaluation vs Observability vs Guardrails

These three are often confused, but each does a different job:

| | Evaluation | Observability | Guardrails |
|---|---|---|---|
| The question | Is it good enough to ship? | What is it doing right now, and why? | Should this one answer go out? |
| When | Before release, on every PR | After release, on live traffic | Inline, during every request |
| Works on | A fixed golden set | Real requests, sampled | The single request in flight |
| Produces | Scores | Traces, dashboards, alerts | Allow / block / redact |
| Stops a bad answer? | No — it stops a bad release | No — it tells you afterwards | Yes — that is its job |
| Tools today | RAGAS · MLflow · CI gate | Langfuse · Prometheus · Grafana | PII scan · injection checks · rate limits |
| Think of it as | The exam | The dashcam | The brakes |

---

## Reference implementation

All code covered in the workshops is based on **Omar Farghaly's** repository:

> https://github.com/OmarFarghaly/ArabicLegalDocumentProject

It is genuinely production-shaped, so we do not build from scratch: we take it apart, understand why each decision was made, and add what is missing.

**Main change:** the original repo serves the LLM with `vLLM` and requires a GPU (`gpus: all` in the compose file). That is not possible in a workshop room, so we use an **API-based LLM** and keep vLLM as an on-screen demo only.

### What we reuse from the reference repo

| Component | Location |
|-----------|----------|
| Column-aware bilingual PDF parser | `src/parsing/pdf_parser.py` |
| Hybrid retrieval (dense + BM25 + RRF) | `src/retrieval/retrieval.py` |
| Qdrant index building | `src/vectordb/build_index.py` |
| RAG endpoint + citation enforcement | `src/api/versions/v1/rag.py` |
| Reranker | `src/reranker/` |
| Semantic cache (Redis) | `src/cache/` |
| Ready QA benchmark | `evaluation/data/civil_code_rag_qa_benchmark.json` |
| Retrieval eval @ k=10 ± reranker | `experiments/evaluation_retrivel.ipynb` |

### What is missing and we build

- RAGAS evaluation as code, not a notebook
- MLflow tracking for chunking experiments
- Langfuse tracing
- Guardrails: PII detection and prompt injection inside retrieved documents
- A real CI gate (lint currently runs with `continue-on-error: true`, so it never blocks)

---

## Out of scope for the day

Deliberately excluded so the day can finish:

- vLLM self-hosting (demo only)
- Airflow / continuous training
- Terraform / IaC
- Canary rollouts
- Knowledge distillation

All are take-home extensions on the same repository.

---

## After the day

For research directions — fine-tuning, RAFT, agentic pipelines — see:

> https://github.com/ayanasser/LegalPolicy_LLM
