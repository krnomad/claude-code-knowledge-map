#!/usr/bin/env bash
set -euo pipefail

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_dir"

uv sync --locked
uv run pytest -q
uv run ruff check src tests scripts
uv run claude-map crawl --manifest config/documents.yaml --output data
uv run claude-map validate --manifest config/documents.yaml --output data
uv run claude-map build-data \
  --corpus data/normalized/json \
  --concepts content/concepts.yaml \
  --output web/public/data/concept-map.json
npm ci --prefix web
npm test --prefix web -- --run
npm run build --prefix web

echo "Refresh complete: web/dist"
