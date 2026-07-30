# Claude Code Knowledge Map Design

## Goal

Create a Korean learning artifact that crawls a deliberately bounded set of
11 official Claude Code documents with Scrapling, reorganizes them around a
small number of high-level concepts and keywords, and presents the result as an
interactive concept map.

The product should help a learner see the forest before reading individual
documents. It should answer three questions:

1. What are the major ideas behind Claude Code?
2. How do those ideas relate to each other?
3. Which official document and section supports each explanation?

## Scope

### Included official documents

The crawl uses a fixed allowlist. Links outside this list are recorded but are
not followed.

#### Core concepts

1. `https://code.claude.com/docs/ko/how-claude-code-works`
2. `https://code.claude.com/docs/ko/features-overview`
3. `https://code.claude.com/docs/ko/claude-directory`
4. `https://code.claude.com/docs/ko/context-window`
5. `https://code.claude.com/docs/ko/prompt-caching`

#### Using Claude Code

6. `https://code.claude.com/docs/ko/memory`
7. `https://code.claude.com/docs/ko/permission-modes`
8. `https://code.claude.com/docs/ko/sessions`
9. `https://code.claude.com/docs/ko/common-workflows`
10. `https://code.claude.com/docs/ko/prompt-library`
11. `https://code.claude.com/docs/ko/best-practices`

For every page, the crawler also requests the corresponding `.md` endpoint.

### Excluded

- Following body links into additional documentation
- Authentication, user accounts, or a database
- Study progress, completion state, quizzes, or reminders
- Reproducing the entire official documentation UI
- Automated publishing to the public internet
- Downloading referenced images during the first version

## Architecture

### 1. Manifest

A version-controlled manifest defines the 11 URLs, Korean title, category, and
display order. The spider may only schedule URLs derived from this manifest.
The manifest is the crawl boundary and the count oracle used by validation.

### 2. Scrapling crawler

`ClaudeDocsSpider` fetches both HTML and official Markdown through Scrapling.
It uses a conservative concurrency limit, identifies itself clearly, retries
transient failures, and obeys the fixed allowlist.

For each page it stores:

- Raw response body
- Final URL and HTTP status
- Fetch timestamp
- Content type
- SHA-256 digest

HTML supports DOM, image, and link inspection. Official Markdown is the primary
source for preserving headings, tables, lists, and code blocks.

### 3. Extraction and normalization

The normalizer converts the two representations into one document record:

- Stable document ID and category
- Canonical URL and Markdown URL
- Korean title and description
- Ordered heading hierarchy with stable section IDs
- Section Markdown and plain text
- Code blocks with language hints
- Tables
- Images with source URL and alt text
- In-scope and outbound links
- Source digests and crawl timestamp

HTML and Markdown titles and heading sets are compared. A mismatch is reported
rather than silently selecting one source.

### 4. Concept synthesis

`content/concepts.yaml` is the reviewable source of truth for the learning
model. It groups extracted material into five top-level concepts:

1. 작동 원리
2. 기억과 맥락
3. 안전과 통제
4. 실전 활용
5. 능력 확장

Each concept contains:

- Name and one-sentence definition
- Why it matters
- Three core questions
- Keywords
- Learner-friendly explanation and example
- Related concept IDs
- Source references using document ID plus section ID

This file is curated from the crawled corpus. The build rejects source
references that do not resolve to a crawled document and heading. This keeps
the recreated explanation traceable to official material.

The frontend consumes a generated `concept-map.json`, not YAML directly.

### 5. Static learning interface

The first screen is a responsive SVG concept map centered on Claude Code. Five
large concept clusters surround the center and use consistent semantic colors.
Relationship lines show how concepts influence one another.

Selecting a cluster opens a side panel with:

- One-sentence mental model
- Why the concept matters
- Three core questions
- Important keywords
- Related official documents
- A link to the detailed explanation

The detailed explanation follows this order:

1. Simple explanation
2. Concrete example
3. Related concepts
4. Official source sections

The interface provides keyword search and a reset-to-overview action. It does
not show progress bars or persist learning state.

The implementation uses a static, buildable web application. It must remain
usable on desktop, tablet, and mobile, with keyboard focus, readable contrast,
and reduced-motion behavior.

## Data layout

```text
config/
  documents.yaml
content/
  concepts.yaml
data/
  raw/
    html/
    markdown/
  normalized/
    markdown/
    json/
  manifest.json
  crawl-report.json
src/
  crawler/
  normalizer/
  validation/
tests/
web/
  public/data/
  src/
```

Raw crawl bodies are reproducible artifacts and remain outside Git by default.
The compact normalized corpus, manifest, reports, and curated concept content
are version controlled.

## Error handling

- Retry transient network and 5xx failures with bounded exponential backoff.
- Treat 4xx responses, redirects outside `code.claude.com`, missing bodies,
  duplicate document IDs, and unexpected page counts as crawl failures.
- Continue processing independent documents so the report shows all failures.
- Do not publish or rebuild the learning interface when validation is partial.
- Preserve the previous validated normalized corpus if a refresh fails.
- Report source drift when HTML and Markdown titles or major headings diverge.

## Validation

### Automated

- Manifest contains exactly 11 unique Korean canonical URLs.
- The crawl produces 11 successful HTML and 11 successful Markdown responses.
- Every normalized document has a title, non-empty body, and heading hierarchy.
- Expected code blocks and tables survive normalization.
- No request URL falls outside the allowlist.
- Every concept source reference resolves to a real document and section.
- Generated JSON satisfies its schema.
- The production frontend build completes.
- UI tests cover opening a concept, keyword filtering, source navigation, reset,
  keyboard interaction, and narrow viewport layout.

### Live acceptance

- Run a real Scrapling crawl against the official pages.
- Review `crawl-report.json` and confirm 11 complete document pairs.
- Compare a sample page's headings, table, code block, and links against the
  live official page.
- Start the built site on `0.0.0.0:4173`.
- Verify HTTP success from loopback and the active Tailscale IPv4 address.
- Open the page in a browser and check the map, side panel, links, responsive
  layout, console, and network errors.

## Tailscale delivery

The current host reports:

- MagicDNS: `mac-mini.tail4ed612.ts.net`
- Tailscale IPv4: `100.72.125.75`

The built static site is served persistently on port `4173`, bound to all
interfaces. Intended tailnet-only URLs are:

- `http://100.72.125.75:4173`
- `http://mac-mini.tail4ed612.ts.net:4173`

These URLs are not considered delivered until the listener, local response,
Tailscale-interface response, and browser rendering have all been verified.

## Deliverables

1. Reproducible Scrapling crawl command
2. Raw HTML and Markdown snapshots
3. Normalized Markdown and structured JSON for 11 documents
4. Crawl and validation report
5. Curated five-cluster concept model with section-level provenance
6. Responsive interactive learning site
7. Persistent local server and verified Tailscale URL

## Success criteria

The work is complete when a learner can open the verified Tailscale URL, see
the five-part Claude Code knowledge map without first reading 11 document
titles, select any concept, understand its mental model and keywords, and reach
the exact official sections supporting the explanation.
