# Workshop 2 · Hybrid Retrieval & RAG API: Qdrant index, retrieval, reranker, LLM, /ask

WORKSHOP := 2

# articles.json is committed from here on: a missing PDF only warns.
PDF_REQUIRED := 0

# torch build: cu132 wheels only when the GPU is usable, CPU wheels otherwise (small download).
TORCH_EXTRA = $(if $(filter gpu,$(HW_MODE)),cu132,cpu)
SYNC_ARGS += --extra $(TORCH_EXTRA)
BANNER += · torch=$(TORCH_EXTRA) · LLM=$(LLM)

API_PORT ?= 4000
API_URL := http://localhost:$(API_PORT)
export API_URL API_PORT

# Workshops 2-3 run Qdrant in Docker and the API on this machine (uvicorn).
# Workshop 4 overrides these to run the whole stack in Docker.
COMPOSE_FILES = -f docker-compose.yaml
COMPOSE = docker compose $(COMPOSE_FILES)
UP_SERVICES = qdrant
API_START = bash scripts/api.sh start
API_STOP = bash scripts/api.sh stop
INDEX_CMD = $(RUN) python scripts/index.py $(if $(FORCE),--force)
# Set by Workshop 4, which brings vLLM.
VLLM_AVAILABLE :=

SETUP += models images
CHECKS += docker image env llm models qdrant health ask
HELP += up down index api ask models images

HELP_up := start Qdrant and the API (in the background, log in logs/api.log)
HELP_down := stop everything make up started
HELP_index := restore the index snapshot, or build it from articles.json (FORCE=1 always rebuilds)
HELP_api := run the API in the foreground on port $(API_PORT)
HELP_ask := ask one question: make ask Q='ما هو سن الرشد؟'
HELP_models := download the embedding and reranker models (setup does it)
HELP_images := pull the Docker images (setup does it)

.PHONY: snapshot up down index api ask models images llm-mode \
	chk-docker chk-image chk-env chk-llm chk-models chk-qdrant chk-health chk-ask

llm-mode:
ifeq ($(LLM),local)
	@[ "$(HW_MODE)" = gpu ] || { echo "LLM=local runs vLLM on the GPU, but HW=$(HW_MODE) ($(HW_REASON)). Use LLM=api."; exit 1; }
	@[ -n "$(VLLM_AVAILABLE)" ] || { echo "LLM=local (vLLM) arrives in Workshop 4. Use LLM=api on this branch."; exit 1; }
else ifneq ($(LLM),api)
	@echo "LLM must be api or local, not '$(LLM)'"; exit 1
endif

up: hw-banner llm-mode
	$(COMPOSE) up -d $(UP_SERVICES)
	@$(API_START)

down:
	@$(API_STOP)
	$(COMPOSE) down --remove-orphans

index:
	@start=$$(date +%s); $(INDEX_CMD) && echo "make index took $$(( $$(date +%s) - start ))s"

# Maintainers: rebuild the index and save data/index/ (commit it when articles.json changes).
snapshot:
	$(RUN) python scripts/index.py --force --snapshot

api:
	$(RUN) uvicorn main:app --host 127.0.0.1 --port $(API_PORT)

ask:
	@$(RUN) python scripts/ask.py $(Q)

models:
	$(RUN) python scripts/warm_cache.py

images:
	@docker info >/dev/null 2>&1 || { echo "Docker is not running: start Docker Desktop (or the docker service) and rerun make setup"; exit 1; }
	$(COMPOSE) pull --ignore-buildable --quiet

chk-docker:
	@docker info >/dev/null 2>&1 || { echo "FIX: Docker is not running: start Docker Desktop / sudo service docker start"; exit 1; }
	@v=$$(docker compose version --short 2>/dev/null) && case "$$v" in 1.*|"") false;; esac \
		&& echo "Docker $$(docker version --format '{{.Server.Version}}'), Compose $$v" \
		|| { echo "FIX: install Docker Compose v2 (docker compose, not docker-compose)"; exit 1; }

chk-image:
	@docker image inspect qdrant/qdrant >/dev/null 2>&1 && echo "qdrant/qdrant pulled" \
		|| { echo "FIX: make images"; exit 1; }

chk-env:
	@$(RUN) python scripts/checks/w2.py env

chk-llm:
	@$(RUN) python scripts/checks/w2.py llm

chk-models:
	@$(RUN) python scripts/checks/w2.py models

chk-qdrant:
	@$(RUN) python scripts/checks/w2.py qdrant

chk-health:
	@$(RUN) python scripts/checks/w2.py health

chk-ask:
	@$(RUN) python scripts/checks/w2.py ask
