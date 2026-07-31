# Offline Claude Code Reader and Technical Atlas Implementation Plan

> **Execution mode:** Inline execution in this task. Work in small test-first batches and verify the public GitHub Pages artifact before completion.

**Goal:** Publish a GitHub Pages experience where the fixed 11 Korean Claude Code documents are readable without `code.claude.com`, with a large full-screen reader, map-return state, and 16 source-linked Technical Atlas visuals.

**Architecture:** A real `krnomad/claude-code-docs` fork owns the scheduled Scrapling mirror and its fail-closed manifest. The knowledge-map repository imports one complete mirror snapshot at build time, converts Markdown to safe reader JSON, generates deterministic SVG/PNG atlas assets from YAML specs, and publishes the existing map plus the reader as one static Pages artifact.

**Tech stack:** Python 3.13, Scrapling, PyYAML, Pillow/CairoSVG, React 18, TypeScript, Vite, Vitest, React Testing Library, `react-markdown`, `remark-gfm`, GitHub Actions, GitHub Pages.

---

## Task 1: Freeze the reader and visual data contracts

**Files:**

- Create: `src/claude_map/reader.py`
- Create: `src/claude_map/visuals.py`
- Modify: `src/claude_map/cli.py`
- Modify: `src/claude_map/models.py`
- Test: `tests/test_reader.py`
- Test: `tests/test_visuals.py`

**Steps:**

1. Add failing tests for a reader catalog containing exactly 11 documents split into the approved 5/6 groups.
2. Add failing tests that require each document payload to contain normalized Markdown, ordered TOC entries, stable section anchors, official URL, mirror metadata, and one document visual ID.
3. Add failing tests that reject missing mirror files, extra documents, hash mismatches, non-Korean URLs, executable MDX, and unresolved in-scope links.
4. Implement the smallest reader importer/normalizer that passes those tests while preserving GFM code fences, tables, lists, links, and explicit heading anchors.
5. Add failing tests for exactly 16 visual specs, 16:9 dimensions, 3–7 nodes, valid edges, alt text, captions, and source references that resolve to imported document sections.
6. Implement YAML loading, source-section hashing, stale detection, SVG generation, PNG generation, and manifest output.
7. Add CLI commands:
   - `claude-map build-reader --mirror-dir ... --manifest ... --output ...`
   - `claude-map build-visuals --documents ... --specs ... --output ...`
8. Run `uv run pytest tests/test_reader.py tests/test_visuals.py -q` and commit the contract batch.

## Task 2: Create the fixed 11-document mirror fork

**Files in `krnomad/claude-code-docs`:**

- Preserve: `LICENSE`
- Modify: `README.md`
- Create: `config/documents.yaml`
- Replace: `scripts/fetch_claude_docs.py`
- Create: `tests/test_fixed_manifest.py`
- Replace: `.github/workflows/update-docs.yml`
- Generate: `docs/*.md`
- Generate: `docs/docs_manifest.json`

**Steps:**

1. Verify whether `krnomad/claude-code-docs` exists; otherwise create it with `gh repo fork posimind/claude-code-docs --clone=false`.
2. Clone the fork into a temporary working directory and retain the upstream MIT license and Anthropic document attribution.
3. Add a failing test that the allowlist is exactly the same 11 `/docs/ko/` URLs as `config/documents.yaml` in the knowledge-map repository.
4. Add failing tests for the expected HTML/Markdown request set, host/path boundary, title/section/content validation, SHA-256 manifest integrity, and atomic replacement behavior.
5. Adapt the mirror fetcher to Scrapling and a staging directory. Only replace `docs/` after all 22 resources and referenced assets validate.
6. Generate the initial Korean snapshot and verify exactly 11 Markdown files plus `docs_manifest.json`.
7. Configure the workflow for manual dispatch and `17 */3 * * *`; run tests before committing generated changes.
8. Commit and push the fork’s `main`, then verify the public manifest and one Markdown file over HTTPS.

## Task 3: Import the mirror snapshot into Pages data

**Files:**

- Create: `content/mirror-snapshot.json`
- Generate: `web/public/data/docs/index.json`
- Generate: `web/public/data/docs/*.json`
- Modify: `.github/workflows/pages.yml`
- Modify: `scripts/refresh.sh`
- Test: `tests/test_reader.py`
- Test: `tests/test_frontend_payload.py`

**Steps:**

1. Add a failing integration test that imports the real fork manifest into a temporary directory and proves the output contains 11 locally renderable documents.
2. Add a failing regression test that no document payload needs `code.claude.com` or `raw.githubusercontent.com` at runtime.
3. Implement snapshot metadata recording the fork commit, update time, file hashes, and source URLs.
4. Generate and commit the reader payload from the verified mirror.
5. Update the Pages workflow to fetch one fork commit, validate its manifest, build reader data, run all tests, and only then upload the static artifact.
6. Add a three-hour schedule and manual dispatch. A failed import/build must not create a new Pages deployment.
7. Run the importer twice and verify identical source input produces byte-identical JSON.

## Task 4: Build the full-screen document library

**Files:**

- Create: `web/src/reader/DocumentReader.tsx`
- Create: `web/src/reader/DocumentCatalog.tsx`
- Create: `web/src/reader/TableOfContents.tsx`
- Create: `web/src/reader/readerState.ts`
- Create: `web/src/reader/markdown.tsx`
- Create: `web/src/reader/DocumentReader.test.tsx`
- Modify: `web/src/App.tsx`
- Modify: `web/src/data.ts`
- Modify: `web/src/types.ts`
- Modify: `web/src/styles.css`
- Modify: `web/package.json`

**Steps:**

1. Add failing UI tests for `#doc=...&section=...&from=...`, local document loading, section scrolling, and return-to-map concept restoration.
2. Add failing tests for the 5/6 grouped catalog, current-document state, TOC links, official-link secondary action, and both focus-mode sidebars.
3. Add failing tests for the mobile document/TOC drawers and keyboard-visible focus.
4. Add `react-markdown` and `remark-gfm`; render only normalized Markdown without raw HTML execution.
5. Implement the fixed top bar, 260px catalog, max-820px 18–19px/1.85 article, 220px TOC, and independent collapse controls.
6. Implement a document-library entry in the map header and replace concept source primary links with `이 사이트에서 읽기`; keep `공식 원문 ↗` secondary.
7. Ensure Pages `BASE_URL` prefixes every JSON/image fetch and download URL.
8. Run `npm test -- --run` and `npm run build` from `web/`.

## Task 5: Author and generate 16 Technical Atlas visuals

**Files:**

- Create: `content/visuals/documents/*.yaml` (11 files)
- Create: `content/visuals/clusters/*.yaml` (5 files)
- Generate: `web/public/visuals/svg/*.svg`
- Generate: `web/public/visuals/png/*.png`
- Generate: `web/public/visuals/manifest.json`
- Test: `tests/test_visuals.py`

**Steps:**

1. Author one source-linked visual spec per fixed document and one synthesis visual per major concept.
2. Use only 3–7 concise Korean nodes per visual, with meaningful directed relationships and section-level source references.
3. Generate deterministic 1600×900 Technical Atlas SVGs using the existing navy/cream/cyan/orange palette.
4. Generate 1600×900 PNG derivatives and validate PNG dimensions and transparency/color mode.
5. Validate every label is inside a safe rectangle, nodes do not overlap, every edge resolves, and all source section hashes match.
6. Verify the manifest reports exactly 11 `document` and 5 `cluster` entries and no stale entries.
7. Open a contact sheet for visual inspection and repair any clipped text, weak hierarchy, or confusing edges.

## Task 6: Integrate visual exploration into map and reader

**Files:**

- Create: `web/src/visuals/AtlasVisual.tsx`
- Create: `web/src/visuals/VisualLightbox.tsx`
- Create: `web/src/visuals/AtlasVisual.test.tsx`
- Modify: `web/src/App.tsx`
- Modify: `web/src/reader/DocumentReader.tsx`
- Modify: `web/src/styles.css`

**Steps:**

1. Add failing tests that a cluster visual appears at the top of each concept detail and a document visual appears between reader title and body.
2. Add failing tests for lightbox open/close, Escape behavior, focus restoration, SVG/PNG downloads, captions, alt text, and source-section jumps.
3. Implement responsive visual cards using local Pages assets only.
4. Implement an accessible full-screen lightbox with constrained zoom and background scroll lock.
5. Add `문서 기반 재구성` and source navigation in both compact and expanded views.
6. Run the full UI suite and production build.

## Task 7: Verify, publish, and inspect the real deployment

**Files:**

- Modify as needed: `README.md`
- Modify as needed: `.github/workflows/pages.yml`

**Steps:**

1. Run `uv run pytest -q`, `uv run ruff check .`, `npm test -- --run`, and `npm run build`.
2. Serve `web/dist` under a repository-like base path and browser-test:
   - map → concept → local source section
   - reader → next document → TOC section
   - focus mode → lightbox → SVG/PNG download
   - reader → map restores the prior concept
   - mobile catalog and TOC drawers
3. Verify the built artifact contains exactly 11 reader JSON files, 16 SVGs, 16 PNGs, and no runtime dependency on the official site.
4. Commit the completed implementation on `codex/offline-doc-reader`.
5. Push the branch, merge it to `main` as authorized by the user’s deployment request, and push `main`.
6. Wait for the Pages workflow to complete successfully.
7. Open the production Pages URL, verify HTTP 200 and one exact local reader deep link, and visually inspect the deployed map, reader, and atlas assets.
8. Report only the deployed GitHub Pages URL.
