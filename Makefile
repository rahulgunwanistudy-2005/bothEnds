.PHONY: run build test

PYTHON := .venv/bin/python

.venv/bin/python:
	uv venv --python 3.11 .venv

build: $(PYTHON)
	uv pip install --python $(PYTHON) -r requirements.txt
	npm --prefix frontend ci --no-audit --no-fund
	npm --prefix frontend run build

run: build
	$(PYTHON) -m uvicorn main:app --host 0.0.0.0 --port 8000

test: $(PYTHON)
	uv pip install --python $(PYTHON) -r requirements-build.txt
	$(PYTHON) -m pytest -q
