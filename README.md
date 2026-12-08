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

---

## Repositories you need

| Repository | What it is |
|---|---|
| **This repo** — [MLOpsMENACommunity/legal-rag-workshop-day](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day) | Workshop guides, agenda, slides links |
| **The code** — [OmarFarghaly/ArabicLegalDocumentProject](https://github.com/OmarFarghaly/ArabicLegalDocumentProject) | The reference implementation every workshop builds on (parser, hybrid retrieval, RAG API, cache, evaluation data) |

---

## Setup — do all of this before the day

> ⚠️ Setup takes about two hours if you leave it for the day. Do it at home, on your own connection.

## Before you start: install the tools

You need four tools: **Git**, **make**, **uv** and **Docker**. Workshop 1 itself only needs the first three, but Docker is required from Workshop 2 on, so install it now.

| Tool | Why | Check |
|---|---|---|
| Git | get the code | `git --version` |
| make | every step is one `make` command | `make --version` |
| uv | installs Python 3.13 and the dependencies (no system Python needed) | `uv --version` |
| Docker + Compose v2 | runs Qdrant (vector database) from Workshop 2 | `docker --version` (24+) · `docker compose version` |

Free disk space: keep **at least 15 GB** free. The models are about 3 GB and the Docker images add more.
Memory: **8 GB RAM** is the minimum; 16 GB is comfortable.

### Windows: install WSL 2 first

The project runs in Linux. On Windows you use **WSL 2** (Windows Subsystem for Linux). Everything below, including `git clone` and `make`, happens **inside the Ubuntu terminal**, not in PowerShell.

1. **Check your Windows version.** You need Windows 10 or Windows 11. Press `Win + R`, type `winver`, press Enter.
2. **Turn on virtualization** if it is off. Task Manager → Performance → CPU should say "Virtualization: Enabled". If not, enable Intel VT-x / AMD SVM in the BIOS/UEFI.
3. **Install WSL.** Open **PowerShell as Administrator** and run:
   ```powershell
   wsl --install
   ```
   If it only prints help text, run `wsl --install -d Ubuntu` instead.
4. **Restart Windows.** Ubuntu opens by itself after the restart. If not, open **Ubuntu** from the Start menu.
5. **Create your Linux username and password.** They are separate from your Windows login. The password does not show while you type, which is normal.
6. **Check that it is WSL 2.** In PowerShell:
   ```powershell
   wsl -l -v
   ```
   The `VERSION` column must say `2`. If it says `1`: `wsl --set-version Ubuntu 2`.
7. **Give WSL enough memory.** By default WSL2 takes about half of your RAM, which is too little for this project on an 8–16 GB laptop. Create the file `C:\Users\<your-username>\.wslconfig` in Windows:
   ```ini
   [wsl2]
   memory=10GB
   swap=8GB
   ```
   Use `memory=5GB` if your PC has 8 GB of RAM. Then run `wsl --shutdown` in PowerShell and reopen Ubuntu. Check with `free -h`.

### Install Docker

**Windows (with WSL 2):**
1. Install **Docker Desktop for Windows** from https://www.docker.com/products/docker-desktop/ and choose the **WSL 2 backend** during setup. Restart if asked.
2. Open Docker Desktop → **Settings → Resources → WSL Integration** → turn on **Ubuntu** → **Apply & Restart**.
3. Keep Docker Desktop **running** whenever you use the project.
4. In the Ubuntu terminal, check:
   ```bash
   docker --version
   docker compose version
   ```

**macOS:** install Docker Desktop and run `xcode-select --install` for git and make.

**Linux:** install Docker Engine and the Compose plugin from https://docs.docker.com/engine/install/ and add yourself to the `docker` group (`sudo usermod -aG docker $USER`, then log out and in).

### Install make, git, curl and uv (in the Ubuntu / Linux terminal)

```bash
sudo apt update && sudo apt install -y make git curl
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Then close and reopen the terminal (or run `source $HOME/.local/bin/env`) and check `uv --version`.

> `uv` is **not** installed with `apt`. Run the `curl` line on its own, as shown above.


### GPU or CPU

- `HW=auto` (the default) uses the GPU only when `nvidia-smi` works **and** Docker can use the GPU; otherwise CPU. macOS is always CPU. Force it with `make setup HW=cpu` or `make up HW=gpu`.
- `LLM=api` (the default) generates with the API in `.env`. `LLM=local` (Workshop 4 on, NVIDIA GPU only) serves the model with vLLM: `make up HW=gpu LLM=local`.
  
## Run this branch

You need **Git**, **make** and **[uv](https://docs.astral.sh/uv/)**. uv installs Python 3.13 for you, so you do not need a system Python. Linux and macOS work as they are; on Windows use **WSL 2**.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh     # once per machine
git clone -b workshop-1-data https://github.com/MLOpsMENACommunity/legal-rag-workshop-day.git
cd legal-rag-workshop-day
git checkout workshop-1-data
make setup      # Python 3.13, dependencies, .env (safe to run again)
make check      # every line green = ready
```
### Download the Arabic legal PDF (Workshop 1)

1. Open the **MLOps Practitioner — Mini Projects and Final Project Handbook**:
   👉 https://drive.google.com/file/d/1NTXz0iNCPitlRezNLLqeDms8SVUZ8MGW/view
2. Go to **Project 2 — LLM / RAG · Arabic Legal Document Q&A** and download the Egyptian Civil Code PDF.
3. Save it as `data/raw/civil_code_1948.pdf`, or run `make pdf PDF_URL=<direct link>`.

`make check` verifies its md5. The parsed corpus (`data/processed/articles.json`) is committed, so Workshops 2–5 work without the PDF.

During the workshop:

| Command | What it does |
|---|---|
| `make count` | count the articles in the PDF |
| `make extract` | PDF → `data/processed/articles.json` |
| `make validate` | schema check + null/empty field report |
| `make test` | unit tests |
| `make help` | everything this branch can do |

**`make check` is red?** Each red line ends with `FIX:` and the command that fixes it. Fix from the top, then run `make check` again. `make doctor` prints your OS, Python, uv, Docker, disk and which `.env` keys are set (never their values): paste it in the workshop group if you are still stuck.

You do not need to clone the reference repo: its code is already in this branch.

## Later branches: Workshops 2–5

### 1. Put your LLM settings in `.env`

`make setup` creates a file called **`.env`** from `.env.example`. Edit **`.env`**, not `.env.example`.

```dotenv
LLM_PROVIDER=openai_compatible
LLM_BASE_URL=
LLM_API_KEY=<your key>
LLM_MODEL=<model name from your provider>
```

### 2. Start the stack and test it

```bash
git checkout workshop-2-rag      # or any later branch
make setup                       # safe to run again
make up                          # Qdrant (Docker) + the API on http://localhost:4000
make index                       # build the vector index from articles.json
make check                       # all lines should be green
make ask Q="ما هو سن الرشد؟"
```
### 3. The API

The API has **no home page**: opening http://localhost:4000 shows nothing useful. Use:

- http://localhost:4000/docs : interactive page, open `POST /ask` → **Try it out**
- http://localhost:4000/health : should show `qdrant: healthy` and `vllm: healthy` (the "vllm" label also covers a hosted API)
- `make ask Q="ما هو سن الرشد؟"` asks it from the terminal.
### 4. Switching branches

```bash
make down                        # stop the API and Qdrant of the current branch
git status                       # should be clean
git checkout workshop-3-evaluation
make setup && make up && make index && make check
```

`.env` is ignored by git, so your settings stay in place on every branch. Run `make down` when you finish, so the next branch does not clash with old containers.

What each later branch adds:

| Branch | Try |
|---|---|
| `workshop-3-evaluation` | `make eval-free`, `make eval`, `make gate`, `make mlflow` |
| `workshop-4-serving` | `make cache-demo`, `make load N=40 C=8` |
| `workshop-5-observability` | `make langfuse-up`, `make w5-app`, `make smoke`, `make w5-test` |

`make eval` uses an LLM as judge, so it spends tokens. Start with `make eval-free LIMIT=5`.

---

The code is in the workshop branches, taken from the reference implementation, [OmarFarghaly/ArabicLegalDocumentProject](https://github.com/OmarFarghaly/ArabicLegalDocumentProject). You do not need to clone it separately.

### On the day: pairs and one repo per pair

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
