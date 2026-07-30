import hashlib
import re
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

from lxml import html as lxml_html

from claude_map.models import (
    CodeBlock,
    DocumentSpec,
    ImageRef,
    NormalizedDocument,
    Section,
    Table,
)

HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*$")
FENCE_RE = re.compile(r"^[ \t]*```([^`]*)$")
HTML_HEADING_RE = re.compile(
    r"""<h([2-6])\s+id=(["'])([^"']+)\2[^>]*>\s*(.*?)\s*</h\1>""",
    re.DOTALL | re.IGNORECASE,
)
HEADING_MARKER_RE = re.compile(
    r"^@@CLAUDE_MAP_HEADING@@ ([2-6]) (\S+) (.+)$"
)
LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)\s]+)(?:\s+['\"][^'\"]+['\"])?\)")
IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+['\"][^'\"]+['\"])?\)")
INLINE_CODE_RE = re.compile(r"`([^`]+)`")
MARKDOWN_TOKEN_RE = re.compile(r"[*_~>#]")


class SourceDriftError(ValueError):
    """Raised when the two official source representations disagree."""


@dataclass(frozen=True)
class MarkdownSection:
    heading: str
    level: int
    source_anchor: str | None
    heading_path: tuple[str, ...]
    body: str


def stable_section_id(document_id: str, heading_path: tuple[str, ...]) -> str:
    material = f"{document_id}\0{' / '.join(heading_path)}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:12]


def normalize_document(
    spec: DocumentSpec,
    html: str,
    markdown: str,
    fetched_at: str,
) -> NormalizedDocument:
    clean_markdown = markdown.strip()
    markdown_title, markdown_sections = parse_markdown_sections(clean_markdown)
    html_title = extract_main_title(html)

    if markdown_title != spec.title:
        raise SourceDriftError(
            f"title mismatch: manifest={spec.title!r}, markdown={markdown_title!r}"
        )
    if html_title != markdown_title:
        raise SourceDriftError(f"title mismatch: html={html_title!r}, markdown={markdown_title!r}")

    sections = [
        Section(
            id=stable_section_id(spec.id, section.heading_path),
            source_anchor=section.source_anchor,
            heading=section.heading,
            level=section.level,
            heading_path=list(section.heading_path),
            markdown=section.body,
            plain_text=markdown_to_plain_text(section.body),
            code_blocks=extract_code_blocks(section.body),
            tables=extract_tables(section.body),
            images=extract_images(section.body, spec.url),
        )
        for section in markdown_sections
    ]
    internal_links, outbound_links = extract_links(clean_markdown, spec.url)

    return NormalizedDocument(
        id=spec.id,
        category=spec.category,
        title=markdown_title,
        canonical_url=spec.url,
        markdown_url=spec.markdown_url,
        fetched_at=fetched_at,
        html_sha256=hashlib.sha256(html.encode("utf-8")).hexdigest(),
        markdown_sha256=hashlib.sha256(markdown.encode("utf-8")).hexdigest(),
        markdown=f"{clean_markdown}\n",
        sections=sections,
        internal_links=internal_links,
        outbound_links=outbound_links,
    )


def extract_main_title(html: str) -> str:
    root = lxml_html.fromstring(html)
    titles = root.xpath("//main//h1[1]//text()")
    if not titles:
        titles = root.xpath("//h1[1]//text()")
    title = " ".join(part.strip() for part in titles if part.strip())
    if not title:
        raise SourceDriftError("title missing from HTML")
    return title


def parse_markdown_sections(markdown: str) -> tuple[str, list[MarkdownSection]]:
    prepared_markdown, uses_html_headings = inject_heading_markers(markdown)
    lines = prepared_markdown.splitlines()
    title: str | None = None
    sections: list[MarkdownSection] = []
    stack: list[tuple[int, str]] = []
    current_heading: str | None = None
    current_level = 0
    current_source_anchor: str | None = None
    current_path: tuple[str, ...] = ()
    body: list[str] = []
    in_fence = False

    def flush() -> None:
        nonlocal body
        if current_heading is not None:
            sections.append(
                MarkdownSection(
                    heading=current_heading,
                    level=current_level,
                    source_anchor=current_source_anchor,
                    heading_path=current_path,
                    body="\n".join(body).strip(),
                )
            )
        body = []

    for line in lines:
        if FENCE_RE.match(line):
            in_fence = not in_fence
            if current_heading is not None:
                body.append(line)
            continue

        marker_match = HEADING_MARKER_RE.match(line)
        if marker_match and not in_fence:
            flush()
            level = int(marker_match.group(1))
            source_anchor = marker_match.group(2)
            heading = marker_match.group(3).strip()
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, heading))
            current_heading = heading
            current_level = level
            current_source_anchor = source_anchor
            current_path = tuple(item[1] for item in stack)
            continue

        heading_match = None if in_fence else HEADING_RE.match(line)
        if not heading_match:
            if current_heading is not None:
                body.append(line)
            continue

        level = len(heading_match.group(1))
        heading = clean_heading(heading_match.group(2))
        if level == 1 and title is None:
            title = heading
            continue
        if uses_html_headings or level == 1:
            if current_heading is not None:
                body.append(line)
            continue

        flush()
        while stack and stack[-1][0] >= level:
            stack.pop()
        stack.append((level, heading))
        current_heading = heading
        current_level = level
        current_source_anchor = None
        current_path = tuple(item[1] for item in stack)

    flush()
    if title is None:
        raise SourceDriftError("title missing from Markdown")
    return title, sections


def inject_heading_markers(markdown: str) -> tuple[str, bool]:
    found = False

    def replace(match: re.Match[str]) -> str:
        nonlocal found
        found = True
        level = match.group(1)
        anchor = match.group(3)
        fragment = lxml_html.fromstring(f"<div>{match.group(4)}</div>")
        heading = " ".join(fragment.text_content().split())
        return f"\n@@CLAUDE_MAP_HEADING@@ {level} {anchor} {heading}\n"

    return HTML_HEADING_RE.sub(replace, markdown), found


def clean_heading(value: str) -> str:
    value = re.sub(r"\s+\{#[^}]+\}\s*$", "", value)
    return INLINE_CODE_RE.sub(r"\1", value).strip()


def extract_code_blocks(markdown: str) -> list[CodeBlock]:
    blocks: list[CodeBlock] = []
    language: str | None = None
    code_lines: list[str] = []
    in_fence = False

    for line in markdown.splitlines():
        match = FENCE_RE.match(line)
        if match and not in_fence:
            in_fence = True
            info = match.group(1).strip()
            language = info.split(maxsplit=1)[0] if info else None
            code_lines = []
        elif match and in_fence:
            blocks.append(CodeBlock(language=language, code="\n".join(code_lines).strip()))
            in_fence = False
        elif in_fence:
            code_lines.append(line)
    return blocks


def extract_tables(markdown: str) -> list[Table]:
    lines = markdown.splitlines()
    tables: list[Table] = []
    index = 0
    while index + 1 < len(lines):
        header = parse_table_row(lines[index])
        divider = parse_table_row(lines[index + 1])
        has_divider = divider and all(re.fullmatch(r":?-{3,}:?", cell) for cell in divider)
        if not header or not has_divider:
            index += 1
            continue

        rows: list[list[str]] = []
        index += 2
        while index < len(lines):
            row = parse_table_row(lines[index])
            if not row:
                break
            rows.append(row)
            index += 1
        tables.append(Table(headers=header, rows=rows))
    return tables


def parse_table_row(line: str) -> list[str] | None:
    stripped = line.strip()
    if not stripped.startswith("|") or not stripped.endswith("|"):
        return None
    return [cell.strip() for cell in stripped[1:-1].split("|")]


def extract_images(markdown: str, base_url: str) -> list[ImageRef]:
    return [
        ImageRef(alt=match.group(1), url=urljoin(base_url, match.group(2)))
        for match in IMAGE_RE.finditer(markdown)
    ]


def extract_links(markdown: str, base_url: str) -> tuple[list[str], list[str]]:
    internal: set[str] = set()
    outbound: set[str] = set()
    for match in LINK_RE.finditer(markdown):
        url = urljoin(base_url, match.group(1))
        parsed = urlparse(url)
        if parsed.netloc == "code.claude.com" and parsed.path.startswith("/docs/"):
            internal.add(url)
        else:
            outbound.add(url)
    return sorted(internal), sorted(outbound)


def markdown_to_plain_text(markdown: str) -> str:
    without_code = re.sub(r"```.*?```", " ", markdown, flags=re.DOTALL)
    without_images = IMAGE_RE.sub(r"\1", without_code)
    without_links = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", without_images)
    without_inline_code = INLINE_CODE_RE.sub(r"\1", without_links)
    without_tokens = MARKDOWN_TOKEN_RE.sub("", without_inline_code)
    return " ".join(without_tokens.split())
