# PII Redaction

POETRY ?= poetry
VENV_DIR = .venv
PYTHON_VERSION = python3

.PHONY: setup run redact query unredact tests

all: setup run 


# Install Poetry dependencies & set up venv
setup:
	@which poetry > /dev/null || (echo "Poetry not found. Installing..."; curl -sSL https://install.python-poetry.org | $(PYTHON_VERSION) -)
	@$(POETRY) config virtualenvs.in-project true  # Ensure virtualenv is inside project folder
	@if [ ! -d "$(VENV_DIR)" ]; then \
		echo "Virtual environment not found. Creating..."; \
		$(POETRY) env use $(PYTHON_VERSION); \
		$(POETRY) install --no-root --quiet; \
	fi


# Process full pipeline, with all 3 steps
run: 
	@$(POETRY) run python src/main.py


redact:
	@$(POETRY) run python src/redact_pii.py

query:
	@$(POETRY) run python src/query_llm.py

unredact:
	@$(POETRY) run python src/unredact_response.py


# Run tests for each step in pipeline
tests:
	@$(POETRY) run python -m pytest tests/ -v


clean:
	@echo "Removing virtual environment..."
	@rm -rf .venv

	
