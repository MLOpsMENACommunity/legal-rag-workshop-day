# Workshop 1 · Arabic Corpus Engineering: PDF -> articles.json

WORKSHOP := 1

# W1 needs the PDF; from W2 on articles.json is committed, so a missing PDF only warns.
PDF_REQUIRED := 1

SETUP += pdf-soft
CHECKS += uv python sync pdf articles tests
CI += extract-verify
HELP += pdf count extract validate extract-verify

HELP_pdf := download the Civil Code PDF from PDF_URL and check its md5
HELP_count := count the articles in the PDF
HELP_extract := PDF -> data/processed/articles.json
HELP_validate := articles.json: schema + null/empty field report
HELP_extract-verify := re-extract the PDF to a temp file: it must equal the committed articles.json

.PHONY: pdf pdf-soft count extract validate extract-verify chk-uv chk-python chk-sync chk-pdf chk-articles chk-tests

pdf:
	@$(RUN) python scripts/pdf.py get --url "$(PDF_URL)"

pdf-soft:
	@$(RUN) python scripts/pdf.py get --url "$(PDF_URL)" --soft

count:
	$(RUN) python -m src.cli.count_pdf_articles

extract:
	$(RUN) python -m src.cli.extract

extract-verify:
	@tmp=$$(mktemp); ARTICLES_JSON=$$tmp $(RUN) python -m src.cli.extract >/dev/null \
		&& cmp -s $$tmp data/processed/articles.json \
		&& echo "the parser reproduces data/processed/articles.json exactly" \
		|| { echo "the parser output differs from data/processed/articles.json"; rm -f $$tmp; exit 1; }; rm -f $$tmp

validate:
	$(RUN) python scripts/checks/w1.py articles
	$(RUN) python -m src.cli.validate_json

chk-uv:
	@$(UV) --version || { echo "FIX: install uv: curl -LsSf https://astral.sh/uv/install.sh | sh"; exit 1; }

chk-python:
	@$(RUN) python -c 'import sys; v = sys.version_info; print(f"Python {v.major}.{v.minor}.{v.micro}"); sys.exit(v[:2] != (3, 13))' \
		|| { echo "FIX: make setup (uv installs Python $(PYTHON_VERSION), no system Python needed)"; exit 1; }

chk-sync:
	@$(UV) sync --locked --check $(SYNC_ARGS) >/dev/null 2>&1 && echo "environment matches uv.lock$(if $(SYNC_ARGS), ($(SYNC_ARGS)))" \
		|| { echo "FIX: make setup"; exit 1; }

chk-pdf:
	@$(RUN) python scripts/pdf.py check --required $(PDF_REQUIRED)

chk-articles:
	@$(RUN) python scripts/checks/w1.py articles

chk-tests:
	@$(RUN) pytest -q -p no:cacheprovider 2>&1 | grep -E ' in [0-9.]+s' | tail -n 1; exit $${PIPESTATUS[0]}
