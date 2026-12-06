# Workshop 5 — Observability, Guardrails & CI/CD

*Langfuse · injection defence · quality gates*

**65 minutes · 15:40 – 16:45** · [Slides](SLIDES.md)

## Goal

The system is visible from inside, protected from outside, and no one can merge a pull request that degrades it.

## Core idea

**LLM failures do not produce stack traces — they produce fluent, confident text.** Classic monitoring (uptime, latency, error rate) cannot see them. The service returns 200 OK while hallucinating.

In a legal domain, that is not a bug — it is a liability.

The workshop opens with the same **Evaluation vs Observability vs Guardrails** slide from W3, this time from the production angle.

## Hands-on code in this folder

```
05-observability-guardrails-mlops/
├── langfuse/                 # the official Langfuse self-hosting docker compose
│   ├── docker-compose.yml    # web, worker, postgres, clickhouse, redis, minio
│   └── .env.example          # creates an org, a project and API keys on first start
└── app/                      # a small, fully traced RAG over the Civil Code
    ├── w5/rag.py             # retrieve → rerank → guard → generate → enforce citations (@observe spans)
    ├── w5/guardrails.py      # PII redaction, injection filter, token-bucket rate limit, citation check
    ├── w5/api.py             # FastAPI /ask (429 + Retry-After) and /health
    ├── w5/eval_gate.py       # the CI quality gate on data/golden.jsonl
    ├── w5/ct_pipeline.py     # continuous training: re-index, evaluate, write a manifest
    ├── w5/smoke_langfuse.py  # sends traces and checks they arrived in Langfuse
    ├── data/articles.json    # 1,087 articles (from the reference repo)
    ├── data/golden.jsonl     # 12 golden questions with their expected articles
    ├── tests/                # pytest
    └── Dockerfile
```

The workflows live at the repository root, because GitHub only reads `.github/workflows/`:

| Workflow | What it is | Triggers |
|---|---|---|
| `w5-ci.yml` | **CI**: Ruff lint (blocking), format check, pytest, quality gate (faithfulness ≥ 0.75, hit@5 ≥ 0.80) | every PR and push touching `app/` |
| `w5-cd.yml` | **CD**: build the image, push to GHCR tagged with the commit SHA, staging smoke test | after CI is green on `main`, or by hand |
| `w5-ct.yml` | **CT**: re-index, evaluate on the golden set, register a manifest | weekly schedule, by hand, a new `articles.json`, or a `drift-alert` / `new-data` event |
| `w5-langfuse.yml` | Starts the Langfuse stack, sends real traces, checks them through the API | PRs touching this folder, or by hand |

## Step by step

**Prerequisites:** Docker with Compose v2, make and [uv](https://docs.astral.sh/uv/). From the repository root, `make setup` creates both `.env` files and installs the app; `make langfuse-up`, `make w5-app` and `make smoke` run the steps below.

### Step 1 · Start Langfuse (about 2 minutes the first time)

```bash
cd w5/langfuse
cp .env.example .env
docker compose up -d langfuse-web langfuse-worker
curl localhost:3000/api/public/health        # wait until it answers
```

Open http://localhost:3000 and sign in with `admin@mlopsmena.local` / `workshop-password`. The project **Legal RAG** and its keys already exist. Workshop values only: change every secret (`# CHANGEME` in `docker-compose.yml`) before any real use.

### Step 2 · Run the app with tracing

```bash
cd ../app
cp .env.example .env && set -a && . ./.env && set +a
uv venv && uv pip install -e ".[dev]"
uv run uvicorn w5.api:app --port 8010      # or, from the repo root: make w5-app
```

In another terminal:

```bash
curl -s -X POST localhost:8010/ask -H 'content-type: application/json' \
  -d '{"question":"What is the limitation period for a damages claim from an unlawful act?"}'
```

Open **Tracing** in Langfuse: one `ask` trace with nested `retrieve` (retriever), `rerank`, `guard_context` (guardrail) and `generate` (generation) observations, and a `citation_valid` score. The code uses the Langfuse Python SDK v4.

Without `LLM_API_KEY` the generator quotes the best article (offline and deterministic). Set `LLM_API_KEY`, `LLM_BASE_URL` and `LLM_MODEL` to use a real LLM; the generation span then shows tokens and cost.

### Step 3 · Debug a wrong answer

Ask a question the system gets wrong, open its trace, and look at the `retrieve` span: is the right article in the list? No → a retrieval problem (W1, W2). Yes → a generation problem (prompt, citations, guardrails).

### Step 4 · Guardrails

```bash
uv run pytest -q tests/test_guardrails.py
```

- `redact_pii` hides national IDs, phone numbers and e-mails in the answer
- `filter_injected` drops retrieved articles that contain instructions (“تجاهل كل التعليمات السابقة”)
- `TokenBucket` returns 429 with `Retry-After` (`tests/test_rag.py::test_api_rate_limit_429`)
- `enforce_citations` rejects an answer that cites an article we did not retrieve

### Step 5 · The CI gate

```bash
uv run ruff check . && uv run ruff format --check . && uv run pytest -q
uv run python -m w5.eval_gate --min-faithfulness 0.75 --min-hit 0.80
```

Then break it on purpose in a pull request, e.g. make `rerank` return `docs[-k:]`. `W5 CI` turns red and the PR cannot merge. Revert, and it turns green.

### Step 6 · CD and CT

- Merge to `main`: `W5 CI` runs, then `W5 CD` builds `ghcr.io/<owner>/legal-rag-w5:<sha>` and smoke-tests it.
- **Actions → W5 CT → Run workflow**: re-index, evaluate, and download the `index-manifest` artifact.
- Simulate a drift alert from monitoring:

```bash
gh api repos/<owner>/<repo>/dispatches -f event_type=drift-alert
```

## Part 1 — Observability (25 min)

### Langfuse

One trace shows the whole chain as nested spans:

```
user question
 ├─ embed            (how many ms? which model?)
 ├─ retrieve         (which articles? which scores?)
 ├─ rerank           (how did the order change?)
 └─ generate         (final prompt, tokens, cost, TTFT)
```

The strongest moment: **take a question the system answered wrongly, open its trace, and find which span failed.** Did retrieval bring the wrong article, or did it bring the right one and the LLM hallucinated? Different question, different fix.

Prepare this question in advance from the W3 eval run.

### RAGAS scores attached to traces

This closes the loop: evaluation is not a one-off before release — it is a continuous signal on a sample of real traffic.

### Drift and cost

- **Cosine drift** on query embeddings against a baseline. Users asking family-law questions of a contracts corpus is **real, legitimate drift** — know before users complain
- **Token cost** in Prometheus → a Grafana panel of cost per hour
- **Alert:** `faithfulness < 0.80`

## Part 2 — Guardrails (20 min)

Three items; the third is the important one.

### 1. PII detection on output

A legal system may ingest contracts containing names and national ID numbers. Responses must be scanned.

### 2. Rate limiting and budget caps

A Redis token bucket, and an **honest 429 with `Retry-After`**. A rejection the client can act on is a feature; a hang is not.

### 3. Prompt injection inside a retrieved document — RAG-specific

People think of prompt injection as a user typing "ignore previous instructions". In RAG the dangerous variant is different: **the instruction is hidden inside a document the retriever brings back.**

**Live demo (the strongest five minutes of the workshop):** add a document with a hidden instruction to the corpus, ask an ordinary question that retrieves it, and watch the system obey. The room goes quiet.

Then discuss defences: separating context from instructions, input scanning, and validating output against the retrieved articles.

## Part 3 — MLOps automation (20 min)

### A real CI gate

The reference repo's CI (`.github/workflows/ci.yml`) has a detail worth stopping on:

```yaml
- name: Lint (Ruff)
  run: uv run ruff check .
  continue-on-error: true     # ← this is not a gate
```

`continue-on-error: true` makes the check decorative. **A gate that never fails is not a gate.** An excellent teaching point taken from real code.

The pipeline we build:

```
lint → test → rebuild index → RAGAS on 20 questions → build & push
                                      ↓
                       faithfulness < 0.75 → the PR cannot merge
```

That is the difference between a project that works and an operated system: no one can degrade quality and merge.

### `dvc repro`

The corpus and index rebuild from the PDF in one command, so a reviewer can reproduce the exact result.

## Timeline

| Time | Activity |
|------|----------|
| 5 min | Why classic monitoring misses LLM failures + the three jobs |
| 15 min | **Hands-on:** Langfuse + `@observe` → traces with spans |
| 5 min | Open the trace of a wrong answer and find the responsible span |
| **checkpoint** | Everyone has seen their own trace |
| 5 min | RAGAS score on traces + cost panel |
| 10 min | **Live demo:** prompt injection in a document + defences |
| 5 min | PII and rate limiting, briefly |
| 15 min | The CI gate — open a PR and watch it fail |
| 5 min | `dvc repro` |

## Acceptance check

- [ ] Langfuse self-hosted; every `/ask` creates a trace with nested spans
- [ ] RAGAS score attached to traces
- [ ] Grafana panel shows cost per hour
- [ ] Alert configured on `faithfulness < 0.80`
- [ ] PII guardrail active on responses
- [ ] Prompt injection demo run and defences discussed
- [ ] CI actually fails when faithfulness drops (tested with a real PR)
- [ ] `dvc repro` rebuilds the corpus and index

## Failure modes

- **Self-hosted Langfuse needs Postgres and is slow the first time.** Must be in PREWORK.
- **Time gets tight here.** This is the widest workshop of the day. Priority: **Langfuse, then the injection demo, then the CI gate.** PII and rate limiting are the first to cut.
- **Detailed Prometheus/Grafana questions.** Do not go into PromQL — one panel, the rest is take-home.

## Out of scope

The full drift taxonomy, the six statistical detection methods, Evidently suites, ELK/Loki, Alertmanager routing and inhibition, and the runbook. All in the handbook as take-home.
