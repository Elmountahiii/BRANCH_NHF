# VeriClaim — one-command tasks. Run `make` to list them.

PY      := .venv/bin/python
STAMP   := .venv/.installed
# Keep the uv download cache off the (small) home partition; override if you like.
export UV_CACHE_DIR ?= /tmp/vericlaim-uv-cache
export UV_LINK_MODE ?= copy

.DEFAULT_GOAL := help
.PHONY: help all setup test test-a1 test-a2 test-a3 pdfs demo clean distclean

help:  ## list targets
	@grep -E "^[a-z0-9-]+:.*##" $(MAKEFILE_LIST) | awk -F ":.*## " '{printf "  make %-10s %s\n", $$1, $$2}'

all: setup pdfs test demo  ## everything: install, build PDFs, test, demo

$(STAMP): requirements.txt
	@if command -v uv >/dev/null; then \
		uv venv -q --allow-existing .venv && uv pip install -q --python $(PY) -r requirements.txt; \
	else \
		python3 -m venv .venv && $(PY) -m pip install -q -r requirements.txt; \
	fi
	@touch $(STAMP)

setup: $(STAMP)  ## create .venv and install requirements (only when requirements.txt changes)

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

demo: $(STAMP)  ## run the pipeline built so far on the 4 cases (make demo CASE=CLM-SYN-003 for one)
	$(PY) -m tools.demo $(CASE)

clean:  ## remove caches
	find . -name __pycache__ -type d -prune -not -path "./.venv/*" -exec rm -rf {} +
	rm -rf .pytest_cache

distclean: clean  ## also remove .venv
	rm -rf .venv
