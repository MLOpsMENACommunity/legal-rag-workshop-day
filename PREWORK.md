# Pre-work — do this before the day

> ⚠️ Setup takes about two hours if you leave it for the day. Do it at home, on your own connection. **Anyone who arrives without it done will not keep up.**

Each workshop has its own branch, and each branch builds on the one before. For every branch the steps are the same:

```bash
git checkout <branch>
make setup      # safe to run again
make check      # every line must be green
```

## 1. Install (once per machine)

| Tool | Check | Install |
|---|---|---|
| Git | `git --version` | macOS: `xcode-select --install` · Linux/WSL: `sudo apt install git` |
| make | `make --version` | macOS: `xcode-select --install` · Linux/WSL: `sudo apt install make` |
| uv | `uv --version` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

You do **not** need to install Python: `make setup` uses uv to install Python **3.13** for the project. On Windows, work inside **WSL 2** (`wsl --install`, then clone the repo inside the Linux file system, not under `/mnt/c`).

## 2. When `make check` is red

- Every red line ends with `FIX:` and what to run. Fix the first red line, then run `make check` again: later checks often depend on earlier ones.
- `make doctor` prints your OS, detected hardware and mode, Python, uv, Docker, free disk and which `.env` keys are set (never their values).
- Still red? Ask Claude or ChatGPT with the red line, then post the red line and the `make doctor` output in the workshop group **before** the day, not on the day.

## 3. Workshop 1 — `workshop-1-data`

```bash
git clone -b workshop-1-data https://github.com/MLOpsMENACommunity/legal-rag-workshop-day.git
cd legal-rag-workshop-day
make setup
```

Get the Civil Code PDF: open the [MLOps Practitioner handbook](https://drive.google.com/file/d/1NTXz0iNCPitlRezNLLqeDms8SVUZ8MGW/view), go to **Project 2 — LLM / RAG · Arabic Legal Document Q&A**, download the PDF and save it as `data/raw/civil_code_1948.pdf` (or `make pdf PDF_URL=<direct link>`). Then:

```bash
make check      # uv, Python 3.13, dependencies, PDF md5, articles.json, unit tests
```

## 4. Workshop 2 — `workshop-2-rag`

From here on you also need **Docker** with **Compose v2** (`docker compose version`). Docker Desktop on macOS and Windows (with the WSL 2 backend), Docker Engine on Linux.

Put your LLM settings in `.env` (any OpenAI-compatible API). A shared workshop key will be provided if you do not have one, but your own key is better (rate limits). **Never commit `.env`.**

```dotenv
LLM_BASE_URL=...
LLM_API_KEY=...
LLM_MODEL=...
```

```bash
git checkout workshop-2-rag
make setup      # + CPU or GPU torch, the 3 models (~2.5 GB), the Qdrant image
make up         # Qdrant in Docker, the API on your machine
make index      # build the index once, at home
make check      # + Docker, LLM call, models, Qdrant points, /health, POST /ask
```

`make setup` prints `HW=cpu` or `HW=gpu` and why. A GPU is used only when `nvidia-smi` works and Docker can use it; force CPU with `make setup HW=cpu`.

## 5. Workshop 3 — `workshop-3-evaluation`

```bash
git checkout workshop-3-evaluation
make setup      # + RAGAS and MLflow
make up
make check      # + make eval-free on 5 questions, MLflow writes a run
```

The RAGAS judge uses `JUDGE_BASE_URL`, `JUDGE_API_KEY` and `JUDGE_MODEL` from `.env`, or your `LLM_*` settings when they are empty. `make eval-mock` rehearses the evaluator without any key.

## 6. Workshop 4 — `workshop-4-serving`

```bash
git checkout workshop-4-serving
make setup      # + Redis image and the backend image for your hardware
make up         # the whole stack in Docker; the first start builds the index
make check      # + image built, Redis, a repeated question hits the semantic cache
```

On a machine with an NVIDIA GPU usable from Docker, `make up HW=gpu` runs the embeddings and the reranker on it. With enough GPU memory, `make up HW=gpu LLM=local` also serves the LLM locally with vLLM (a large image: pull it at home).

## 7. Workshop 5 — `workshop-5-observability`

```bash
git checkout workshop-5-observability
make setup          # + the w5 app, both .env files, the Langfuse images (pull them at home)
make up             # the stack + self-hosted Langfuse on http://localhost:3000
make check          # + Langfuse healthy, traced requests arrive in Langfuse
```

Sign in to Langfuse with `admin@mlopsmena.local` / `workshop-password` (workshop values only).
