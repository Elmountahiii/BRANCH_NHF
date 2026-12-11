# VeriClaim — one-command tasks. Run `make` to list them.

# Windows gets its own venv folder so it never clashes with a Linux/WSL .venv
ifeq ($(OS),Windows_NT)
VENV    := .venv-win
PY      := $(VENV)/Scripts/python.exe
PYTHON  ?= py -3.11
# the plain npm shell script would be run by WSL bash
NPM     := npm.cmd
else
VENV    := .venv
PY      := $(VENV)/bin/python
PYTHON  ?= python3
NPM     := npm
endif
STAMP     := $(VENV)/.installed
WEB_STAMP := frontend/node_modules/.installed
# Keep the uv download cache off the (small) home partition; override if you like.
export UV_CACHE_DIR ?= /tmp/vericlaim-uv-cache
export UV_LINK_MODE ?= copy

.DEFAULT_GOAL := help
.PHONY: help all setup vision run backend frontend test test-a1 test-a2 test-a3 pdfs demo clean distclean

help:  ## list targets
	@grep -E "^[a-z0-9-]+:.*##" $(MAKEFILE_LIST) | awk -F ":.*## " '{printf "  make %-10s %s\n", $$1, $$2}'

all: setup pdfs test demo  ## everything: install, build PDFs, test, demo

$(STAMP): requirements.txt
	@if command -v uv >/dev/null; then \
		uv venv -q --allow-existing $(VENV) && uv pip install -q --python $(PY) -r requirements.txt; \
	else \
		$(PYTHON) -m venv $(VENV) && $(PY) -m pip install -q -r requirements.txt; \
	fi
	@touch $(STAMP)

$(WEB_STAMP): frontend/package.json frontend/package-lock.json
	$(NPM) --prefix frontend install
	@touch $(WEB_STAMP)

# created once, with the LLM off so the app runs without Ollama
.env:
	sed 's/^LLM_MODEL=.*/LLM_MODEL=/' .env.example > .env

setup: $(STAMP) $(WEB_STAMP) .env  ## install Python + frontend dependencies and create .env

$(VENV)/.vision-installed: $(STAMP)
	@if command -v uv >/dev/null; then \
		uv pip install --python $(PY) ultralytics; \
	else \
		$(PY) -m pip install ultralytics; \
	fi
	@touch $@

vision: $(VENV)/.vision-installed  ## install YOLO in the selected Python environment

run: setup  ## start backend (:8000) and frontend (:5173); Ctrl+C stops both
	@echo "App: http://localhost:5173   API docs: http://localhost:8000/docs"
	@$(MAKE) --no-print-directory -j2 backend frontend

backend: $(STAMP) .env  ## start the API only
	$(PY) -m uvicorn api.main:app --port 8000 --env-file .env --reload --reload-dir api --reload-dir vericlaim

frontend: $(WEB_STAMP)  ## start the React app only, against the live API
	VITE_USE_MOCKS=false $(NPM) --prefix frontend run dev -- --strictPort

test: $(STAMP)  ## run the whole test suite
	$(PY) -m pytest -q

test-a1: $(STAMP)  ## ingestion tests
	$(PY) -m pytest -q tests/test_ingestion.py

test-a2: $(STAMP)  ## form agent tests
	$(PY) -m pytest -q tests/test_form_agent.py

test-a3: $(STAMP)  ## document agent tests
	$(PY) -m pytest -q tests/test_document_agent.py

pdfs: $(STAMP)  ## rebuild test PDFs in tests/fixtures/docs/
	$(PY) tools/make_pdfs.py

demo: $(STAMP)  ## run the full pipeline on the 4 reference cases (set CASE for one)
	$(PY) -m tools.demo $(CASE)

clean:  ## remove caches
	find . -name __pycache__ -type d -prune -not -path "./.venv/*" -exec rm -rf {} +
	rm -rf .pytest_cache

distclean: clean  ## also remove the venv and node_modules
	rm -rf $(VENV) frontend/node_modules

# ---- Docker ----
.PHONY: docker-up docker-down docker-user
COMPOSE := docker compose --env-file .env.docker

.env.docker:  ## random secrets for the containers (git-ignored)
	@python3 tools/docker_env.py

docker-up: .env.docker  ## build and start everything: app :8080, emails :8025
	$(COMPOSE) up -d --build

docker-down:  ## stop the containers (data is kept)
	$(COMPOSE) down

docker-user: .env.docker  ## create a staff account: make docker-user NAME=you ROLE=reviewer
	$(COMPOSE) exec api python -m tools.add_user $(NAME) $(ROLE)
