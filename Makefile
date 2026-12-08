PYTHON ?= .venv/bin/python

.PHONY: qa lint typecheck

qa: lint typecheck

lint:
	"$(PYTHON)" -m ruff check .

typecheck:
	PYRIGHT_PYTHON_GLOBAL_NODE=1 PYRIGHT_PYTHON_NODEJS_WHEEL=0 "$(PYTHON)" -m pyright --project . --pythonpath "$(PYTHON)" --warnings
