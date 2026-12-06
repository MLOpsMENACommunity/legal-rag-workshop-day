# Workshop 1 — Arabic Corpus Engineering

**MLOps MENA Bootcamp · From PDF to Production — Arabic Legal RAG in One Day**
Presenter: Mohammed Samy · [Slides](https://claude.ai/artifact/R2Mcwur69puABdJoYSSdXQ) · Opening slides: [AI Architecture Design](https://claude.ai/artifact/JwPnPDyYNrJcdyH3Yb7ApW)

> **This branch is Workshop 1.** It contains the data part only: the PDF parser, the CLI and the corpus tests. No embeddings, no API yet.
> The code is taken from the reference implementation, [OmarFarghaly/ArabicLegalDocumentProject](https://github.com/OmarFarghaly/ArabicLegalDocumentProject), cut at the point this workshop needs.

## One branch per workshop

Each branch builds on the one before it. Start the day on `workshop-1-data` and switch branch at every checkpoint.

| Branch | Workshop | What the code contains |
|---|---|---|
| [`workshop-1-data`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-1-data) | W1 · Arabic Corpus Engineering **← you are here** | Parser, CLI, corpus `articles.json`, corpus tests |
| [`workshop-2-rag`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-2-rag) | W2 · Hybrid Retrieval & RAG API | + embeddings, Qdrant index, hybrid retrieval, reranker, LLM client, prompt, `/ask` API |
| [`workshop-3-evaluation`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-3-evaluation) | W3 · RAG Evaluation | + evaluation notebooks (retrieval and RAGAS answers) and result charts |
| [`workshop-4-serving`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-4-serving) | W4 · Serving & Performance Optimization | + semantic cache (Redis), Dockerfile, full `docker compose` with vLLM, indexer |
| [`workshop-5-observability`](https://github.com/MLOpsMENACommunity/legal-rag-workshop-day/tree/workshop-5-observability) | W5 · Observability, Guardrails & CI/CD | + Langfuse, guardrails, CI/CD/CT workflows (`w5/`, `.github/workflows/`) |

```bash
git fetch origin
git checkout workshop-1-data
```

## Run this branch

You need **Git**, **make** and **[uv](https://docs.astral.sh/uv/)**. uv installs Python 3.13 for you, so you do not need a system Python. Linux and macOS work as they are; on Windows use **WSL 2**.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh     # once per machine
git clone -b workshop-1-data https://github.com/MLOpsMENACommunity/legal-rag-workshop-day.git
cd legal-rag-workshop-day
make setup      # Python 3.13, dependencies, .env (safe to run again)
make pdf PDF_URL=<direct link to the PDF>   # or save it yourself as data/raw/civil_code_1948.pdf
make check      # every line green = ready
```

The PDF is the Egyptian Civil Code from the [MLOps Practitioner handbook](https://drive.google.com/file/d/1NTXz0iNCPitlRezNLLqeDms8SVUZ8MGW/view), Project 2. `make check` verifies its md5, so a wrong or partial file shows up red.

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

---

## The workshop

*PDF parsing · normalization · validation*

**70 minutes · 10:20 – 11:30** · [Slides](https://claude.ai/artifact/R2Mcwur69puABdJoYSSdXQ)

## Goal

Turn the bilingual, two-column Egyptian Civil Code PDF into `articles.json` — **one record per article**, with its hierarchy and citation, validated by tests.

## Why this is the most important workshop of the day

People come to RAG wanting to work on embeddings and vector databases. In practice, **most Arabic RAG failures happen here**, in parsing. A silent parsing bug becomes a hallucination three steps later, and the model gets the blame.

The message to land: **the PDF is not your corpus — it is your raw input.**

## Code we walk through

`src/parsing/pdf_parser.py` from the [reference repo](https://github.com/OmarFarghaly/ArabicLegalDocumentProject/blob/main/src/parsing/pdf_parser.py) — around 400 lines, every decision deliberate.

| Function | Concept it teaches |
|----------|--------------------|
| `extract_word_lines()` | Separating Arabic/English columns by coordinates, not by text dump |
| `scalar_pos()` | Page + y → one number, so the whole document can be ordered |
| `extract_bold_english_lines()` | Bold text as a heading signal, instead of regex on content |
| `build_context_timeline()` | Tracking Part/Book/Chapter/Section while scanning |
| `find_articles()` | `Article 451` (a heading) vs `Article 444.` (a reference in text) |
| `find_repealed_ranges()` | Repealed articles — flag, never delete |
| `strip_arabic_article_label()` | Removing the leading Arabic article label |

Note the sort key on `arabic_lines`:

```python
key=lambda l: (l.page, round(l.y0, 1), -l.x0)   # -x0 is the RTL fix
```

This is the nicest line in the parser: one minus sign solves right-to-left ordering.

## Target schema

```json
{
  "article_number": 147,
  "book": "Obligations or Personal Rights",
  "chapter": "Sources of Obligations",
  "section": "Contracts",
  "topic": "The Effects of a Contract",
  "text_ar": "...",
  "text_en": "...",
  "is_repealed": false,
  "source_page": 34,
  "citation": "Egyptian Civil Code, Article 147"
}
```

> Teaching point: the reference repo writes `ar_text`; the handbook specifies `text_ar`. A small mismatch, but it breaks anyone building on top. Spend a minute on why a schema must be a written contract, not an assumption.

## Real challenges in Arabic legal data

The core of the workshop. Show a before/after on a real article for each:

1. **Two-column layouts interleave** — `pdftotext` mixes Arabic and English mid-sentence
2. **RTL and glyph issues** — text comes back reversed or with broken letters
3. **Arabic-Indic numerals** — ١٤٧ → 147, stored as an integer you can sort and range-query
4. **Repealed articles** — articles 54–80 are repealed. "This article was repealed" is a correct, useful answer; a system that drops them hallucinates around the gap
5. **Hierarchy lives in headings** — capture it in the same pass; far cheaper than re-parsing
6. **Diacritics, hamza and alef forms** — the same word becomes different tokens without consistent normalization

## Timeline

| Time | Activity |
|------|----------|
| 10 min | The PDF on screen; `pdftotext` on two pages so the room sees the mess |
| 15 min | Coordinate-based extraction and why it works (`extract_word_lines`) |
| 10 min | The context timeline — how article 147 knows its chapter |
| **checkpoint** | Everyone has `articles.json` with 1000+ records |
| 15 min | **Hands-on:** validation tests, written by participants |
| 10 min | Chunking by article, not token count — why 512-token windows destroy citations |
| 10 min | DVC: `dvc add` for the PDF and JSON + a `dvc.yaml` stage |

## Hands-on

Participants write `tests/test_corpus.py` themselves, with four assertions:

```python
def test_article_numbers_contiguous(articles): ...
def test_every_record_has_arabic_text(articles): ...
def test_no_record_is_absurdly_long(articles): ...   # a giant record = a failed split
def test_repealed_articles_are_flagged(articles): ...  # 54–80
```

Quick to write, and it surfaces real bugs immediately.

## Acceptance check

- [ ] `articles.json` exists, one record per article
- [ ] `article_number` is an integer in Western digits
- [ ] 20 random articles checked by eye — Arabic reads correctly, not reversed
- [ ] Repealed articles have `is_repealed: true`
- [ ] All 4 tests pass
- [ ] `dvc status` is clean

## Failure modes

- **Someone rushes to embeddings without validation.** Stop them.
- **"Why not have an LLM do the parsing?"** A fair question. Answer: expensive, non-deterministic, and not reproducible. Leave room: a hybrid (rules plus an LLM for edge cases) is a respectable design.
- **PyMuPDF fails to install** — common on Apple Silicon. PREWORK covers it.

## Out of scope

OCR, scanned PDFs, table extraction. Our PDF is text-based by design.

