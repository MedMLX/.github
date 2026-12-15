PYTHON ?= .venv/bin/python

.PHONY: qa lint typecheck test

qa: lint typecheck test

lint:
	"$(PYTHON)" -m ruff check .

typecheck:
	PYRIGHT_PYTHON_GLOBAL_NODE=1 PYRIGHT_PYTHON_NODEJS_WHEEL=0 "$(PYTHON)" -m pyright --project . --pythonpath "$(PYTHON)" --warnings

test:
	@cairo_lib=""; \
	if [ -z "$${DYLD_FALLBACK_LIBRARY_PATH:-}" ] && command -v brew >/dev/null 2>&1; then \
		cairo_prefix="$$(brew --prefix cairo 2>/dev/null || true)"; \
		if [ -n "$$cairo_prefix" ] && [ -d "$$cairo_prefix/lib" ]; then \
			cairo_lib="$$cairo_prefix/lib"; \
		fi; \
	fi; \
	DYLD_FALLBACK_LIBRARY_PATH="$${DYLD_FALLBACK_LIBRARY_PATH:-$$cairo_lib}" "$(PYTHON)" -m unittest discover -s tools -p "test_*.py"
