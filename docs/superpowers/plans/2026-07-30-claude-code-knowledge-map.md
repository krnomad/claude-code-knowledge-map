# Claude Code Knowledge Map Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Crawl 11 Korean Claude Code documents with Scrapling and deliver a source-backed interactive concept map over the active Tailscale network.

**Architecture:** A Python pipeline owns the fixed crawl manifest, Scrapling fetches HTML and official Markdown, and normalization produces a compact corpus with stable section IDs. A curated YAML concept model references those section IDs and is compiled into JSON consumed by a static React application. The production build is served on `0.0.0.0:4173` and verified through the host's Tailscale IPv4 address.

**Tech Stack:** Python 3.11 via `uv`, Scrapling, PyYAML, Pydantic 2, pytest, Ruff, React 19, TypeScript, Vite, Vitest, Testing Library, responsive SVG, Python `ThreadingHTTPServer`, tmux, Tailscale.

## Global Constraints

- Crawl exactly the 11 Korean canonical URLs in the approved design.
- Fetch both HTML and the corresponding `.md` endpoint through Scrapling.
- Never follow body links outside the fixed allowlist.
- Store raw HTML and Markdown outside Git; version normalized data, reports, and concept content.
- Organize the learning UI around exactly five clusters: 작동 원리, 기억과 맥락, 안전과 통제, 실전 활용, 능력 확장.
- Every recreated explanation must resolve to official document and section evidence.
- Do not add accounts, a database, progress tracking, completion state, quizzes, or reminders.
- Do not download referenced images in the first version.
- Serve the production build on `0.0.0.0:4173`.
- Do not claim Tailscale delivery until listener, loopback, Tailscale-interface, and browser checks pass.

## File map

```text
pyproject.toml                         Python dependencies and tool configuration
uv.lock                                Reproducible Python environment
config/documents.yaml                  Fixed 11-document crawl manifest
content/concepts.yaml                  Curated five-cluster learning model
src/claude_map/models.py               Pydantic data contracts
src/claude_map/manifest.py             Manifest loading and allowlist validation
src/claude_map/normalize.py            HTML/Markdown section normalization
src/claude_map/spider.py               Scrapling Spider and response capture
src/claude_map/pipeline.py             Crawl orchestration, atomic writes, report
src/claude_map/concepts.py             Evidence validation and frontend JSON build
src/claude_map/cli.py                  crawl, validate, and build-data commands
scripts/serve_site.py                  Static production server on port 4173
scripts/refresh.sh                     Reproducible refresh/build entrypoint
tests/fixtures/                        Small deterministic HTML/Markdown fixtures
tests/test_manifest.py                 Crawl boundary tests
tests/test_normalize.py                Document normalization tests
tests/test_pipeline.py                 Crawl/report/atomicity tests
tests/test_concepts.py                 Evidence and generated-data tests
web/package.json                       Frontend commands and dependencies
web/src/types.ts                       Generated-data TypeScript contracts
web/src/lib/filterConcepts.ts          Pure keyword search behavior
web/src/components/ConceptMap.tsx      Responsive SVG concept landscape
web/src/components/DetailPanel.tsx     Selected-concept learning panel
web/src/components/SourceList.tsx      Official evidence links
web/src/App.tsx                        UI state and page composition
web/src/styles.css                     Responsive visual system
web/src/**/*.test.tsx                  UI behavior and accessibility tests
web/public/data/concept-map.json       Generated frontend payload
data/normalized/json/                  Normalized document records
data/normalized/markdown/              Clean reading copies
data/manifest.json                     Crawl run metadata
data/crawl-report.json                 Validation report
README.md                              Run, refresh, and Tailscale usage
```

---

### Task 1: Python foundation and fixed manifest

**Files:**
- Create: `pyproject.toml`
- Create: `config/documents.yaml`
- Create: `src/claude_map/__init__.py`
- Create: `src/claude_map/models.py`
- Create: `src/claude_map/manifest.py`
- Create: `tests/test_manifest.py`

**Interfaces:**
- Produces: `DocumentSpec`, `Manifest`, `load_manifest(path: Path) -> Manifest`
- Produces: `Manifest.target_urls() -> tuple[str, ...]` containing 22 unique URLs
- Produces: `Manifest.is_allowed(url: str) -> bool`

- [ ] **Step 1: Write failing manifest tests**

```python
from pathlib import Path

import pytest

from claude_map.manifest import load_manifest


def test_manifest_has_exact_approved_boundary() -> None:
    manifest = load_manifest(Path("config/documents.yaml"))
    assert len(manifest.documents) == 11
    assert len(set(manifest.target_urls())) == 22
    assert all(url.startswith("https://code.claude.com/docs/ko/") for url in manifest.target_urls())
    assert sum(doc.category == "core-concepts" for doc in manifest.documents) == 5
    assert sum(doc.category == "using-claude-code" for doc in manifest.documents) == 6


def test_manifest_rejects_unapproved_urls(tmp_path: Path) -> None:
    path = tmp_path / "documents.yaml"
    path.write_text(
        "documents:\n"
        "  - id: bad\n"
        "    title: bad\n"
        "    category: core-concepts\n"
        "    url: https://example.com/docs/bad\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="code.claude.com"):
        load_manifest(path)
```

- [ ] **Step 2: Run the tests and verify the expected import failure**

Run: `uv run pytest tests/test_manifest.py -v`

Expected: FAIL because `claude_map.manifest` does not exist.

- [ ] **Step 3: Add Python configuration and typed manifest models**

Configure `pyproject.toml` with `requires-python = ">=3.11"`, runtime
dependencies `scrapling`, `pydantic>=2`, and `pyyaml`, and development
dependencies `pytest`, `pytest-cov`, and `ruff`. Define:

```python
class DocumentSpec(BaseModel):
    id: str
    title: str
    category: Literal["core-concepts", "using-claude-code"]
    url: HttpUrl

    @property
    def markdown_url(self) -> str:
        return f"{str(self.url).rstrip('/')}.md"


class Manifest(BaseModel):
    documents: tuple[DocumentSpec, ...]

    def target_urls(self) -> tuple[str, ...]:
        return tuple(
            url
            for document in self.documents
            for url in (str(document.url), document.markdown_url)
        )

    def is_allowed(self, url: str) -> bool:
        return url in set(self.target_urls())
```

`load_manifest` must reject duplicate IDs, duplicate URLs, non-HTTPS URLs,
hosts other than `code.claude.com`, paths outside `/docs/ko/`, and any count
other than 11.

- [ ] **Step 4: Enter the exact 11 approved documents in display order**

Use IDs derived from the path, the Korean titles in the design, and category
values `core-concepts` for the first five and `using-claude-code` for the last
six.

- [ ] **Step 5: Run foundation checks**

Run: `uv lock && uv run pytest tests/test_manifest.py -v && uv run ruff check src tests`

Expected: all tests and lint checks PASS.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml uv.lock config src/claude_map tests/test_manifest.py
git commit -m "feat: define Claude docs crawl boundary"
```

---

### Task 2: HTML and Markdown normalization

**Files:**
- Create: `tests/fixtures/how-claude-code-works.html`
- Create: `tests/fixtures/how-claude-code-works.md`
- Create: `src/claude_map/normalize.py`
- Create: `tests/test_normalize.py`

**Interfaces:**
- Consumes: `DocumentSpec`
- Produces: `normalize_document(spec, html, markdown, fetched_at) -> NormalizedDocument`
- Produces: stable section IDs from `sha256(f"{document_id}\\0{heading_path}")[:12]`
- Produces: normalized Markdown with navigation and footer content removed

- [ ] **Step 1: Save minimal representative fixtures**

The HTML fixture must contain `main`, headings, a table, a fenced-code
equivalent, one image, one approved link, and one outbound link. The Markdown
fixture must contain the same title, heading path, table, fenced code block,
image, and links using content copied only in short test-sized fragments.

- [ ] **Step 2: Write failing normalization tests**

```python
def test_normalize_preserves_learning_structure(sample_spec, fixture_text):
    document = normalize_document(
        sample_spec,
        fixture_text("how-claude-code-works.html"),
        fixture_text("how-claude-code-works.md"),
        "2026-07-30T00:00:00Z",
    )
    assert document.title == "Claude Code의 작동 방식"
    assert [section.heading for section in document.sections] == [
        "에이전트 루프",
        "도구",
    ]
    assert document.sections[1].code_blocks[0].code == "claude --model opus"
    assert document.sections[1].tables[0].headers == ["범주", "할 수 있는 것"]
    assert len(document.outbound_links) == 1
    assert document.sections[0].id == stable_section_id(
        "how-claude-code-works", ("에이전트 루프",)
    )


def test_normalize_rejects_title_drift(sample_spec, fixture_text):
    markdown = fixture_text("how-claude-code-works.md").replace(
        "# Claude Code의 작동 방식", "# 다른 제목"
    )
    with pytest.raises(SourceDriftError, match="title"):
        normalize_document(sample_spec, fixture_text("how-claude-code-works.html"), markdown, NOW)
```

- [ ] **Step 3: Run tests and verify failure**

Run: `uv run pytest tests/test_normalize.py -v`

Expected: FAIL because `normalize_document` is undefined.

- [ ] **Step 4: Implement focused normalizer helpers**

Implement `extract_main_html`, `parse_markdown_sections`,
`stable_section_id`, `extract_links`, `extract_code_blocks`, and
`extract_tables`. Use the official Markdown as the canonical section text and
HTML only for cross-checking title, headings, images, and link targets.

Define Pydantic contracts `CodeBlock`, `Table`, `Section`,
`NormalizedDocument`, and `SourceDriftError`. Preserve heading order and
parent paths. Do not include sidebar, page feedback, or global footer text.

- [ ] **Step 5: Run normalization checks**

Run: `uv run pytest tests/test_normalize.py -v && uv run ruff check src tests`

Expected: all tests PASS.

- [ ] **Step 6: Commit**

```bash
git add src/claude_map/models.py src/claude_map/normalize.py tests/fixtures tests/test_normalize.py
git commit -m "feat: normalize Claude docs with source checks"
```

---

### Task 3: Scrapling spider, atomic pipeline, and crawl report

**Files:**
- Create: `src/claude_map/spider.py`
- Create: `src/claude_map/pipeline.py`
- Create: `src/claude_map/cli.py`
- Create: `tests/test_pipeline.py`

**Interfaces:**
- Consumes: `Manifest`, `normalize_document`
- Produces: `CapturedResponse(url, status, content_type, body, fetched_at, sha256)`
- Produces: `run_crawl(manifest_path: Path, output_root: Path) -> CrawlReport`
- Produces CLI: `uv run claude-map crawl --manifest config/documents.yaml --output data`

- [ ] **Step 1: Write failing pipeline tests with an injected fetch runner**

```python
def test_pipeline_writes_only_after_complete_validation(tmp_path, manifest, fake_fetch_runner):
    report = run_crawl(
        manifest_path=Path("config/documents.yaml"),
        output_root=tmp_path,
        fetch_runner=fake_fetch_runner.complete_pair_set(manifest),
    )
    assert report.expected_documents == 11
    assert report.successful_html == 11
    assert report.successful_markdown == 11
    assert report.valid is True
    assert len(list((tmp_path / "normalized/json").glob("*.json"))) == 11


def test_pipeline_preserves_previous_corpus_on_partial_failure(
    tmp_path, manifest, fake_fetch_runner
):
    previous = tmp_path / "normalized/json/sentinel.json"
    previous.parent.mkdir(parents=True)
    previous.write_text('{"valid": true}', encoding="utf-8")
    with pytest.raises(CrawlIncompleteError):
        run_crawl(
            Path("config/documents.yaml"),
            tmp_path,
            fake_fetch_runner.missing_one_markdown(manifest),
        )
    assert previous.read_text(encoding="utf-8") == '{"valid": true}'
```

- [ ] **Step 2: Run tests and verify failure**

Run: `uv run pytest tests/test_pipeline.py -v`

Expected: FAIL because `run_crawl` does not exist.

- [ ] **Step 3: Implement the Scrapling spider**

Create a `ClaudeDocsSpider(Spider)` whose instance `start_urls` is the exact
22-target tuple. Set conservative concurrency to `4`, retries to `3`, and a
short download delay. `parse(response: Response)` yields one captured item
containing URL, status, content type, raw response body, UTC timestamp, and
digest. Reject redirects whose final URL is not allowed.

Keep `run_scrapling(target_urls) -> list[CapturedResponse]` behind a callable
boundary so tests inject deterministic fixture responses without network use.

- [ ] **Step 4: Implement atomic orchestration**

Write all raw and normalized outputs to a sibling temporary directory created
with `tempfile.TemporaryDirectory`. Validate 22 unique successful responses and
11 normalized records. Only then replace `data/normalized`, `data/manifest.json`,
and `data/crawl-report.json`. On failure, copy the failure report to
`data/crawl-report.failed.json` while leaving the prior valid corpus intact.

- [ ] **Step 5: Add the CLI**

Expose commands:

```text
claude-map crawl --manifest PATH --output PATH
claude-map validate --manifest PATH --output PATH
claude-map build-data --corpus PATH --concepts PATH --output PATH
```

The crawl command exits non-zero for partial responses, drift, or validation
failure and prints the report path without printing full document bodies.

- [ ] **Step 6: Run pipeline checks**

Run: `uv run pytest tests/test_pipeline.py -v && uv run ruff check src tests`

Expected: all tests PASS.

- [ ] **Step 7: Commit**

```bash
git add src/claude_map/spider.py src/claude_map/pipeline.py src/claude_map/cli.py tests/test_pipeline.py
git commit -m "feat: add atomic Scrapling crawl pipeline"
```

---

### Task 4: Live crawl and curated concept evidence

**Files:**
- Create: `content/concepts.yaml`
- Create: `src/claude_map/concepts.py`
- Create: `tests/test_concepts.py`
- Generate: `data/normalized/json/*.json`
- Generate: `data/normalized/markdown/*.md`
- Generate: `data/manifest.json`
- Generate: `data/crawl-report.json`

**Interfaces:**
- Consumes: 11 normalized documents and `content/concepts.yaml`
- Produces: `validate_concepts(model, corpus) -> list[ValidationIssue]`
- Produces: `build_frontend_payload(model, corpus) -> ConceptMapPayload`

- [ ] **Step 1: Run the first real crawl**

Run:

```bash
uv run claude-map crawl \
  --manifest config/documents.yaml \
  --output data
```

Expected: report shows 11 HTML successes, 11 Markdown successes, zero
out-of-scope requests, and `valid: true`. If the official DOM or Scrapling API
differs from fixtures, adjust only the smallest adapter and add a regression
fixture before rerunning.

- [ ] **Step 2: Inspect the normalized heading inventory**

Run:

```bash
uv run python -m claude_map.cli validate \
  --manifest config/documents.yaml \
  --output data
```

Expected: print one compact row per document with document ID, title, section
count, code count, table count, and digest; exit zero.

- [ ] **Step 3: Write failing evidence tests**

```python
def test_all_five_clusters_have_resolvable_evidence(corpus):
    model = load_concepts(Path("content/concepts.yaml"))
    assert [cluster.id for cluster in model.clusters] == [
        "agent-system",
        "context-memory",
        "safety-control",
        "practical-use",
        "extension",
    ]
    assert all(len(cluster.core_questions) == 3 for cluster in model.clusters)
    assert all(cluster.source_refs for cluster in model.clusters)
    assert validate_concepts(model, corpus) == []


def test_invalid_section_reference_is_rejected(corpus, concept_yaml):
    model = concept_yaml.with_reference("missing-document", "missing-section")
    issues = validate_concepts(model, corpus)
    assert issues[0].code == "unresolved-source"
```

- [ ] **Step 4: Implement concept contracts and evidence validation**

Define `SourceRef(document_id, section_id)`, `ConceptCluster`,
`ConceptMapModel`, and `ConceptMapPayload`. Reject duplicate keywords,
unresolved source references, fewer or more than five clusters, missing
related concept IDs, empty explanations, and fewer or more than three core
questions.

- [ ] **Step 5: Curate the five concept clusters from the live corpus**

Use only section IDs present in the normalized JSON. Cover these evidence
families:

- `agent-system`: agent loop, model, tools, accessible environment
- `context-memory`: context window, CLAUDE.md, auto memory, prompt caching,
  `.claude` directory
- `safety-control`: permission modes, sessions, checkpointing, steering
- `practical-use`: common workflows, prompt library, best practices
- `extension`: Skills, MCP, hooks, subagents, plugins

Each cluster must contain a Korean definition, why-it-matters paragraph, three
questions, 5–10 keywords, a concrete example, 2–4 related cluster IDs, and at
least three official section references.

- [ ] **Step 6: Run evidence validation**

Run: `uv run pytest tests/test_concepts.py -v && uv run claude-map validate --manifest config/documents.yaml --output data`

Expected: all tests PASS and every concept reference resolves.

- [ ] **Step 7: Commit**

```bash
git add content src/claude_map/concepts.py tests/test_concepts.py data/normalized data/manifest.json data/crawl-report.json
git commit -m "content: synthesize source-backed Claude concepts"
```

---

### Task 5: Frontend payload generation

**Files:**
- Modify: `src/claude_map/concepts.py`
- Modify: `src/claude_map/cli.py`
- Create: `tests/test_frontend_payload.py`
- Generate: `web/public/data/concept-map.json`

**Interfaces:**
- Consumes: validated `ConceptMapModel` and normalized corpus
- Produces: JSON fields `generatedAt`, `sourceCount`, `clusters`, `documents`
- Produces: each source item with `title`, `url`, `sectionHeading`, `sectionId`

- [ ] **Step 1: Write a failing deterministic-payload test**

```python
def test_frontend_payload_is_deterministic(corpus, concepts):
    first = build_frontend_payload(concepts, corpus, generated_at=FIXED_TIME)
    second = build_frontend_payload(concepts, reversed(corpus), generated_at=FIXED_TIME)
    assert first.model_dump(mode="json") == second.model_dump(mode="json")
    assert first.source_count == 11
    assert len(first.clusters) == 5
    assert all(source.url.startswith("https://code.claude.com/docs/ko/") for cluster in first.clusters for source in cluster.sources)
```

- [ ] **Step 2: Run the test and verify failure**

Run: `uv run pytest tests/test_frontend_payload.py -v`

Expected: FAIL until deterministic sorting and resolved source objects exist.

- [ ] **Step 3: Implement and generate payload**

Sort clusters by curated display order, keywords alphabetically, related IDs by
cluster order, and sources by manifest order plus section order. Serialize
UTF-8 JSON with Korean characters unescaped and a trailing newline.

Run:

```bash
uv run claude-map build-data \
  --corpus data/normalized/json \
  --concepts content/concepts.yaml \
  --output web/public/data/concept-map.json
```

- [ ] **Step 4: Run payload checks**

Run: `uv run pytest tests/test_frontend_payload.py -v && uv run ruff check src tests`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/claude_map/concepts.py src/claude_map/cli.py tests/test_frontend_payload.py web/public/data/concept-map.json
git commit -m "feat: generate concept map frontend data"
```

---

### Task 6: Responsive concept-map interface

**Files:**
- Create: `web/package.json`
- Create: `web/package-lock.json`
- Create: `web/tsconfig.json`
- Create: `web/vite.config.ts`
- Create: `web/index.html`
- Create: `web/src/main.tsx`
- Create: `web/src/types.ts`
- Create: `web/src/data.ts`
- Create: `web/src/components/ConceptMap.tsx`
- Create: `web/src/components/DetailPanel.tsx`
- Create: `web/src/components/SourceList.tsx`
- Create: `web/src/App.tsx`
- Create: `web/src/styles.css`
- Create: `web/src/App.test.tsx`

**Interfaces:**
- Consumes: `/data/concept-map.json` as `ConceptMapPayload`
- Produces: selected cluster ID in React state
- Produces: keyboard-selectable SVG cluster buttons and side panel

- [ ] **Step 1: Add frontend dependencies and failing interaction test**

Use React, React DOM, Vite, TypeScript, Vitest, jsdom, Testing Library, and
`@testing-library/jest-dom`.

```tsx
it("opens a concept and exposes its source-backed learning panel", async () => {
  render(<App initialData={fixturePayload} />);
  await userEvent.click(screen.getByRole("button", { name: /기억과 맥락/ }));
  expect(screen.getByRole("heading", { name: "기억과 맥락" })).toBeVisible();
  expect(screen.getByText("핵심 질문")).toBeVisible();
  expect(screen.getAllByRole("link", { name: /공식 문서/ })).not.toHaveLength(0);
});

it("returns from a selected concept to the complete forest", async () => {
  render(<App initialData={fixturePayload} />);
  await userEvent.click(screen.getByRole("button", { name: /실전 활용/ }));
  await userEvent.click(screen.getByRole("button", { name: /전체 지도/ }));
  expect(screen.queryByRole("complementary")).not.toBeInTheDocument();
});
```

- [ ] **Step 2: Run tests and verify failure**

Run: `cd web && npm test -- --run`

Expected: FAIL because the components do not exist.

- [ ] **Step 3: Implement the concept landscape**

Render a semantic central hub and five fixed-position SVG cluster buttons.
Use SVG paths for relationship lines and HTML overlays only where accessible
button semantics require them. Selecting a cluster updates URL hash
`#concept=<id>` and opens `DetailPanel`; browser back restores the prior view.

Apply the approved visual direction: warm neutral canvas, dark central hub,
blue context, red control, amber practice, green extension, indigo operation.
Avoid force-directed movement, decorative animation, and layout jitter.

- [ ] **Step 4: Implement the side panel and source list**

Display definition, why it matters, three core questions, keywords, example,
related concepts, and official source links. External links open in a new tab
with `rel="noreferrer"`. Related-concept buttons change selection without
leaving the map.

- [ ] **Step 5: Add responsive and accessibility behavior**

Desktop uses map plus a 360px side panel. Tablet overlays the panel. Mobile
renders the five clusters as a connected vertical constellation above the
panel. Provide visible focus, `prefers-reduced-motion`, minimum 44px targets,
Korean line-height of at least 1.55, and WCAG AA text contrast.

- [ ] **Step 6: Run frontend checks**

Run: `cd web && npm test -- --run && npm run build`

Expected: tests PASS and `web/dist/index.html` exists.

- [ ] **Step 7: Commit**

```bash
git add web
git commit -m "feat: build interactive Claude concept map"
```

---

### Task 7: Keyword search and evidence-first detail navigation

**Files:**
- Create: `web/src/lib/filterConcepts.ts`
- Create: `web/src/lib/filterConcepts.test.ts`
- Modify: `web/src/App.tsx`
- Modify: `web/src/components/ConceptMap.tsx`
- Modify: `web/src/styles.css`
- Modify: `web/src/App.test.tsx`

**Interfaces:**
- Produces: `filterConcepts(clusters, query) -> Set<string>`
- Matches Korean title, definition, keywords, and source document titles
- Empty query returns all cluster IDs

- [ ] **Step 1: Write failing search tests**

```ts
it("matches keywords and source document titles", () => {
  expect([...filterConcepts(fixtureClusters, "CLAUDE.md")]).toEqual(["context-memory"]);
  expect([...filterConcepts(fixtureClusters, "권한 모드")]).toEqual(["safety-control"]);
});

it("normalizes whitespace and case", () => {
  expect([...filterConcepts(fixtureClusters, "  mCp  ")]).toEqual(["extension"]);
});
```

- [ ] **Step 2: Run tests and verify failure**

Run: `cd web && npm test -- --run src/lib/filterConcepts.test.ts`

Expected: FAIL because `filterConcepts` does not exist.

- [ ] **Step 3: Implement search and map emphasis**

Normalize with `trim().toLocaleLowerCase("ko-KR")`. When a query is active,
matching clusters retain full color and nonmatching clusters reduce opacity
without becoming unfocusable. Show a compact “N개 큰 개념에서 찾음” result
count. `Escape` clears search before it closes the detail panel.

- [ ] **Step 4: Add evidence navigation coverage**

Extend the UI test to assert that each rendered source link includes a
canonical Claude Code URL and section anchor, and that choosing a related
concept replaces panel contents and URL hash.

- [ ] **Step 5: Run frontend checks**

Run: `cd web && npm test -- --run && npm run build`

Expected: all tests and build PASS.

- [ ] **Step 6: Commit**

```bash
git add web/src
git commit -m "feat: add keyword-guided concept exploration"
```

---

### Task 8: Reproducible refresh, persistent serving, and live acceptance

**Files:**
- Create: `scripts/refresh.sh`
- Create: `scripts/serve_site.py`
- Create: `tests/test_serve_site.py`
- Create: `README.md`

**Interfaces:**
- Produces: `./scripts/refresh.sh` for crawl → validate → data build → UI build
- Produces: `uv run python scripts/serve_site.py --root web/dist --host 0.0.0.0 --port 4173`
- Produces: Tailscale URLs documented only after verification

- [ ] **Step 1: Write failing server security tests**

```python
def test_resolve_path_serves_spa_and_blocks_traversal(tmp_path):
    root = tmp_path / "dist"
    root.mkdir()
    (root / "index.html").write_text("ok", encoding="utf-8")
    assert resolve_request_path(root, "/concept/agent-system") == root / "index.html"
    with pytest.raises(ValueError, match="outside site root"):
        resolve_request_path(root, "/../../etc/passwd")
```

- [ ] **Step 2: Run the server test and verify failure**

Run: `uv run pytest tests/test_serve_site.py -v`

Expected: FAIL because `resolve_request_path` does not exist.

- [ ] **Step 3: Implement refresh and static serving**

`refresh.sh` runs, in order:

```text
uv sync --locked
uv run pytest
uv run claude-map crawl --manifest config/documents.yaml --output data
uv run claude-map build-data --corpus data/normalized/json --concepts content/concepts.yaml --output web/public/data/concept-map.json
npm ci --prefix web
npm test --prefix web -- --run
npm run build --prefix web
```

`serve_site.py` serves only files under the resolved `web/dist` root, returns
`index.html` for application paths, supplies UTF-8 content types, and exposes
`/healthz` as JSON `{"status":"ok"}`.

- [ ] **Step 4: Write runbook documentation**

Document prerequisites, crawl boundary, commands, generated paths, refresh
failure behavior, raw-data Git policy, concept provenance, start/stop commands,
and both expected Tailscale address formats.

- [ ] **Step 5: Run all automated checks**

Run:

```bash
uv run pytest -v
uv run ruff check src tests scripts
npm test --prefix web -- --run
npm run build --prefix web
git diff --check
```

Expected: all commands PASS.

- [ ] **Step 6: Start a persistent production server**

Resolve any existing listener before starting. Use an explicit tmux session:

```bash
tmux new-session -d -s claude-code-map \
  "cd /Users/krnomad/Documents/Codex/2026-07-29/https-github-com-d4vinci-scrapling-claude && uv run python scripts/serve_site.py --root web/dist --host 0.0.0.0 --port 4173"
```

Expected: `lsof -nP -iTCP:4173 -sTCP:LISTEN` shows the Python process on
`*:4173`, and `tmux has-session -t claude-code-map` exits zero.

- [ ] **Step 7: Verify loopback and Tailscale interfaces**

Run:

```bash
curl --fail --silent http://127.0.0.1:4173/healthz
curl --fail --silent http://100.72.125.75:4173/healthz
curl --fail --silent http://mac-mini.tail4ed612.ts.net:4173/healthz
```

Expected: every command returns `{"status":"ok"}`. Re-read
`tailscale status --json` immediately before this step and substitute the
current self IP and DNS name if they changed.

- [ ] **Step 8: Perform browser acceptance**

Open the Tailscale URL in the in-app browser. Verify:

- all five clusters are visible and correctly labeled;
- selecting each cluster opens the correct content;
- keyword search returns the expected cluster;
- source links target `code.claude.com/docs/ko/`;
- mobile-width layout remains readable;
- browser console has no errors;
- network requests return no 4xx or 5xx responses.

- [ ] **Step 9: Commit**

```bash
git add scripts tests/test_serve_site.py README.md
git commit -m "ops: serve knowledge map over Tailscale"
```

- [ ] **Step 10: Final verification snapshot**

Run:

```bash
git status --short
git log --oneline --decorate -10
uv run pytest -q
npm test --prefix web -- --run
curl --fail --silent http://100.72.125.75:4173/healthz
```

Expected: clean worktree, all tests PASS, and Tailscale health returns
`{"status":"ok"}`.
