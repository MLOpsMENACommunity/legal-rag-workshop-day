# Which workshop introduces which file

Each `workshop-N` branch contains workshops 1..N and nothing from a later workshop.
`scripts/check_scope.sh` (run by `make scope` and by CI) fails if a file on branch N is not listed
below under a workshop <= N, or if branch N deleted a file that branch N-1 has.

Patterns are in backticks; `*` and `**` match across `/`. When you add a file, list it under the
workshop that introduces it, on the lowest branch where it appears, then merge forward
(W1 → W2 → W3 → W4 → W5) with `git merge`.

## Workshop 1 — Arabic Corpus Engineering

- Repo and docs: `README.md` `PREWORK.md` `AGENDA.md` `WORKSHOP_FILES.md` `civil_code_parser_explained.md` `docs/architecture/**`
- Tooling: `Makefile` `make/w1.mk` `scripts/hw.sh` `scripts/run_checks.sh` `scripts/doctor.sh` `scripts/check_scope.sh` `scripts/pdf.py` `scripts/checks/w1.py`
- CI: `.github/workflows/ci.yml`
- Python project: `pyproject.toml` `uv.lock` `.python-version` `.env.example` `.gitignore`
- Data: `.dvc/**` `.dvcignore` `data/raw/.gitignore` `data/raw/civil_code_1948.pdf.dvc` `data/raw/civil_code_1948.pdf` `data/processed/articles.json`
- Code: `src/cli/**` `src/config/**` `src/logger/**` `src/parsing/**` `src/schemas/**` `src/utils/**`
- Tests: `tests/__init__.py` `tests/conftest.py` `tests/unit/__init__.py` `tests/unit/test_arabic_text.py` `tests/unit/test_pdf_parser.py` `tests/unit/test_schema_config.py`

## Workshop 2 — Hybrid Retrieval & RAG API

- Tooling: `make/w2.mk` `scripts/index.py` `scripts/api.sh` `scripts/ask.py` `scripts/warm_cache.py` `scripts/checks/w2.py`
- CI: `.github/workflows/e2e.yml` `.github/workflows/lock.yml` `.github/ci/fake_llm.py`
- Run: `main.py` `docker-compose.yaml` `data/index/**` `try_prompt.py` `experiments/experiment.ipynb`
- Code: `src/api/**` `src/embeddings/**` `src/llm/**` `src/prompt_template/**` `src/reranker/**` `src/retrieval/**` `src/vectordb/**`
- Tests: `tests/unit/test_build_index.py` `tests/unit/test_prompt_template.py` `tests/unit/test_retrieval_normalization.py` `tests/unit/test_vllm_client.py` `tests/unit/test_llm_providers.py` `tests/unit/test_ask_route.py` `tests/unit/test_import_paths.py`

## Workshop 3 — RAG Evaluation

- Tooling: `make/w3.mk` `scripts/checks/w3.py` `scripts/eval_mock.py`
- Code: `src/evaluation/**`
- Data and config: `evaluation/**`
- Notebooks: `experiments/evaluation_rag_response.ipynb` `experiments/evaluation_retrivel.ipynb`
- Tests: `tests/unit/test_evaluation.py`

## Workshop 4 — Serving & Performance Optimization

- Tooling: `make/w4.mk` `scripts/checks/w4.py` `scripts/wait_backend.sh` `scripts/load_test.py`
- Containers: `Dockerfile` `.dockerignore` `docker-compose.gpu.yaml` `docker-compose.vllm.yaml` `docker/**` `SERVING.md`
- Code: `src/cache/**`
- Tests: `tests/unit/test_health.py` `tests/unit/test_index_if_changed.py`

## Workshop 5 — Observability, Guardrails & CI/CD

- Tooling: `make/w5.mk`
- The traced app and Langfuse: `w5/**`
- Workflows: `.github/workflows/w5-ci.yml` `.github/workflows/w5-cd.yml` `.github/workflows/w5-ct.yml` `.github/workflows/w5-langfuse.yml`
