.PHONY: check install lint format test treat release-archives

check: lint test

install:
	uv sync --locked

lint:
	uv run ruff check .

format:
	uv run ruff format .

test:
	uv run pytest

treat:
	uv run vocabulary-dataset

release-archives:
	uv run vocabulary-dataset-release-archives
