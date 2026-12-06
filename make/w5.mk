# Workshop 5 · Observability, Guardrails & CI/CD: Langfuse, the traced w5 app, CI/CD/CT workflows

WORKSHOP := 5

# Self-hosted Langfuse (official compose) in w5/langfuse, the traced app in w5/app.
LANGFUSE = docker compose -f w5/langfuse/docker-compose.yml
LANGFUSE_URL := http://localhost:3000
W5_PORT ?= 8010
# The app reads its settings (Langfuse keys, optional LLM) from w5/app/.env.
W5 = cd w5/app && set -a && . ./.env && set +a &&

SETUP += w5-env w5-install langfuse-images
CHECKS += langfuse smoke
CI += w5-install w5-test
HELP += langfuse-up langfuse-down w5-app smoke w5-test

HELP_langfuse-up := start self-hosted Langfuse on $(LANGFUSE_URL) (admin@mlopsmena.local / workshop-password)
HELP_langfuse-down := stop Langfuse (data kept in Docker volumes)
HELP_w5-app := run the traced w5 app on http://localhost:$(W5_PORT) (POST /ask)
HELP_smoke := send traced requests and check they arrived in Langfuse
HELP_w5-test := the w5 app's lint, tests and quality gate (what the W5 CI workflow runs)

# make up / make down also start / stop Langfuse on this branch.
up: langfuse-up
down: langfuse-down

.PHONY: w5-env w5-install langfuse-images langfuse-up langfuse-down w5-app smoke w5-test chk-langfuse chk-smoke

w5-env:
	@for d in w5/langfuse w5/app; do \
		if [ -f $$d/.env ]; then echo "$$d/.env exists, kept as is"; else cp $$d/.env.example $$d/.env && echo "created $$d/.env"; fi; \
	done

w5-install:
	cd w5/app && $(UV) venv -q --allow-existing --python $(PYTHON_VERSION) && $(UV) pip install -q -e ".[dev]"

langfuse-images:
	$(LANGFUSE) pull --quiet

langfuse-up:
	$(LANGFUSE) up -d langfuse-web langfuse-worker
	@for i in $$(seq 1 120); do \
		curl -sf $(LANGFUSE_URL)/api/public/health >/dev/null && { echo "Langfuse up on $(LANGFUSE_URL) (waited $$((i * 2))s)"; exit 0; }; \
		sleep 2; \
	done; echo "Langfuse did not answer; see: $(LANGFUSE) logs langfuse-web"; exit 1

langfuse-down:
	$(LANGFUSE) down

w5-app:
	$(W5) $(RUN) uvicorn w5.api:app --port $(W5_PORT)

smoke:
	$(W5) $(RUN) python -m w5.smoke_langfuse

w5-test:
	cd w5/app && $(RUN) ruff check . && $(RUN) ruff format --check . && $(RUN) pytest -q \
		&& $(RUN) python -m w5.eval_gate --min-faithfulness 0.75 --min-hit 0.80 --out eval_report.json

chk-langfuse:
	@curl -sf $(LANGFUSE_URL)/api/public/health >/dev/null && echo "Langfuse healthy on $(LANGFUSE_URL)" \
		|| { echo "FIX: make langfuse-up"; exit 1; }

chk-smoke:
	@out=$$($(W5) $(RUN) python -m w5.smoke_langfuse 2>&1); rc=$$?; \
	if [ $$rc -eq 0 ]; then echo "$$out" | tail -n 1; else echo "FIX: traces did not reach Langfuse: make langfuse-up, check LANGFUSE_* in w5/app/.env ($$(echo "$$out" | tail -n 1 | cut -c1-80))"; exit 1; fi
