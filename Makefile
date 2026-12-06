# Legal RAG workshop day: one command per step.
#
#   make setup    install Python 3.13, dependencies, .env, models, images, PDF
#   make check    one green/red line per check
#   make help     what this branch can do
#
# This file holds what every branch shares. Each workshop branch adds its own
# fragment in make/wN.mk, so branch N knows about workshops 1..N only.

SHELL := /bin/bash
.DEFAULT_GOAL := help

# HW=auto|cpu|gpu decides the torch build, the Docker build and the compose files.
HW ?= auto
# LLM=api|local decides where generation runs (Workshop 2 onwards).
LLM ?= api
# Where `make pdf` downloads the Civil Code PDF from. Empty: print where to get it.
PDF_URL ?=

PYTHON_VERSION := 3.13
UV := uv
# `uv run` must never re-sync: a plain sync would replace the torch build that
# `make setup` chose for this machine.
export UV_NO_SYNC := 1
RUN := $(UV) run --no-sync

# The hardware decision is made once and passed down to sub-makes as HW=cpu|gpu.
HW_DECISION := $(shell bash scripts/hw.sh $(HW))
HW_MODE := $(firstword $(HW_DECISION))
HW_REASON := $(wordlist 2,60,$(HW_DECISION))

# Filled in by the workshop fragments.
SETUP :=
CHECKS :=
HELP := setup check test lint doctor help clean
CI :=
SYNC_ARGS :=
BANNER :=
WORKSHOP := 0

HELP_setup := install Python $(PYTHON_VERSION), dependencies, .env and everything this branch needs (safe to rerun)
HELP_check := one green/red line per check, exit 1 if any is red
HELP_test := unit tests for this branch
HELP_lint := ruff, the same gate CI runs
HELP_doctor := hardware, mode, Python, uv, Docker, disk, .env keys (never values)
HELP_help := this list
HELP_clean := remove caches and logs (keeps .env, .venv and data)

-include make/*.mk

MAKE_SUB := $(MAKE) --no-print-directory HW=$(HW_MODE) LLM=$(LLM)

.PHONY: help setup _setup check test lint doctor clean hw-banner uv-python env-file sync sync-locked ci _ci scope

help:
	@echo "Workshop $(WORKSHOP) branch. Usage: make <target> [HW=auto|cpu|gpu] [LLM=api|local]"
	@echo
	@$(foreach t,$(HELP),printf "  %-12s %s\n" "$(t)" "$(HELP_$(t))";)

hw-banner:
	@echo "HW=$(HW_MODE) ($(HW_REASON))$(BANNER)"

setup: hw-banner
	@$(MAKE_SUB) _setup
	@echo "Setup done. Next: make check"

_setup: uv-python env-file sync $(SETUP)

uv-python:
	@command -v $(UV) >/dev/null || { echo "uv is not installed: curl -LsSf https://astral.sh/uv/install.sh | sh"; exit 1; }
	$(UV) python install $(PYTHON_VERSION)

env-file:
	@if [ -f .env ]; then echo ".env exists, kept as is"; else cp .env.example .env && echo "created .env from .env.example: fill in the empty values"; fi

sync:
	$(UV) sync --python $(PYTHON_VERSION) $(SYNC_ARGS)

check: hw-banner
	@bash scripts/run_checks.sh "$(MAKE_SUB) -s" $(CHECKS)

test:
	$(RUN) pytest -q

lint:
	$(RUN) ruff check .

scope:
	bash scripts/check_scope.sh

doctor:
	@HW_MODE="$(HW_MODE)" HW_REASON="$(HW_REASON)" LLM="$(LLM)" WORKSHOP="$(WORKSHOP)" bash scripts/doctor.sh

clean:
	rm -rf .pytest_cache .ruff_cache logs
	find . -name __pycache__ -type d -prune -not -path './.venv/*' -exec rm -rf {} +

# What CI runs on every branch: no GPU, no LLM key.
ci:
	@$(MAKE) --no-print-directory HW=cpu LLM=api _ci

_ci: uv-python env-file sync-locked lint test scope $(CI)

# CI only: fail if uv.lock does not match pyproject.toml (students use `sync`).
sync-locked:
	$(UV) sync --locked --python $(PYTHON_VERSION) $(SYNC_ARGS)
