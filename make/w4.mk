# Workshop 4 · Serving & Performance: the whole stack in Docker, semantic cache, vLLM option

WORKSHOP := 4

# Compose files from the two knobs:
#   HW=gpu     + docker-compose.gpu.yaml   (GPU for the indexer and the backend)
#   LLM=local  + docker-compose.vllm.yaml  (vLLM service; the backend generates with it)
COMPOSE_FILES = -f docker-compose.yaml \
	$(if $(filter gpu,$(HW_MODE)),-f docker-compose.gpu.yaml) \
	$(if $(filter local,$(LLM)),-f docker-compose.vllm.yaml)

# The backend runs in Docker from here on: make up starts everything and waits for it.
UP_SERVICES =
API_START = bash scripts/wait_backend.sh "$(COMPOSE)"
API_STOP = true
VLLM_AVAILABLE := 1

# The Docker build uses the same torch variant as the local environment.
TORCH_VARIANT = $(TORCH_EXTRA)
export TORCH_VARIANT
# Models are read from your Hugging Face cache (filled by make models), mounted read-only.
HF_CACHE_DIR ?= $(if $(HF_HOME),$(HF_HOME),$(HOME)/.cache/huggingface)
export HF_CACHE_DIR
VLLM_MODEL ?= Qwen/Qwen3-2B
# Rough floor for Qwen3-2B in bf16 with an 8k context; vLLM may not start below it.
VLLM_MIN_VRAM_MB ?= 8000
export VLLM_MODEL

# make check talks to vLLM directly when it generates.
ifeq ($(LLM),local)
export CHECK_LLM_BASE_URL := http://localhost:8000/v1
export CHECK_LLM_MODEL := $(VLLM_MODEL)
endif

SETUP += build
CHECKS += build redis cache
HELP += build cache-demo load

HELP_build := build the backend image for HW (cpu: small CPU torch, gpu: CUDA torch)
HELP_cache-demo := ask the same question twice: the second answer comes from the semantic cache
HELP_load := concurrent load test on /ask: make load N=40 C=8

N ?= 40
C ?= 8

.PHONY: build cache-demo load vram-check index-first chk-build chk-redis chk-cache

build: hw-banner
	$(COMPOSE) build backend

# Before the stack starts: Qdrant first, then `make index` on the host restores the snapshot
# (seconds) and records it in .index-state, so the indexer container has nothing to rebuild.
up: vram-check index-first

index-first:
	$(COMPOSE) up -d --wait qdrant
	@$(INDEX_CMD)

vram-check:
ifeq ($(LLM),local)
	@vram=$$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits 2>/dev/null | head -n 1 | tr -d ' '); \
	if [ -n "$$vram" ] && [ "$$vram" -lt $(VLLM_MIN_VRAM_MB) ]; then \
		echo "WARNING: this GPU has $$vram MB; $(VLLM_MODEL) needs about $(VLLM_MIN_VRAM_MB) MB. vLLM may fail to start: use LLM=api."; \
	fi
endif

cache-demo:
	@$(RUN) python scripts/ask.py "ما هو سن الرشد؟" | tail -n 1
	@$(RUN) python scripts/ask.py "ما هو سن الرشد؟" | tail -n 1

load:
	$(RUN) python scripts/load_test.py $(N) $(C)

chk-build:
	@docker image inspect arabic-legal-document-backend:$(TORCH_VARIANT) >/dev/null 2>&1 \
		&& echo "image arabic-legal-document-backend:$(TORCH_VARIANT) built (HW=$(HW_MODE))" \
		|| { echo "FIX: make build HW=$(HW_MODE)"; exit 1; }

chk-redis:
	@[ "$$($(COMPOSE) exec -T redis redis-cli ping 2>/dev/null)" = "PONG" ] && echo "redis answers PONG" \
		|| { echo "FIX: redis is not up: make up"; exit 1; }

chk-cache:
	@$(RUN) python scripts/checks/w4.py cache
