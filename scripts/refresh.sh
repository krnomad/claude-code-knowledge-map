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
uv run claude-map build-reader \
  --corpus data/normalized/json \
  --mirror-commit "$(jq -r '.commit' content/mirror-snapshot.json)" \
  --mirror-updated-at "$(jq -r '.updated_at' content/mirror-snapshot.json)" \
  --asset-manifest content/reader-assets.json \
  --output web/public/data/docs
uv run claude-map build-visuals \
  --corpus data/normalized/json \
  --specs content/visuals \
  --output web/public/visuals
npm ci --prefix web
npm test --prefix web -- --run
npm run build --prefix web

echo "Refresh complete: web/dist"
