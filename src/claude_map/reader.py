import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote

from claude_map.concepts import DOCUMENT_ORDER
from claude_map.models import NormalizedDocument

HTML_HEADING_RE = re.compile(
    r"<h([2-6])\s+id=[\"']([^\"']+)[\"'][^>]*>\s*(.*?)\s*</h\1>",
    re.DOTALL | re.IGNORECASE,
)
EXECUTABLE_MDX_RE = re.compile(r"<(?:[A-Z][A-Za-z0-9]*)(?:\s|/?>)")
INTERACTIVE_COMPONENT_RE = re.compile(
    r"export const (?P<name>PromptLibrary|ClaudeExplorer|ContextWindow)\s*=.*?"
    r"<(?P=name)\b[^>]*/>",
    re.DOTALL,
)
WRAPPER_WITH_TITLE_RE = re.compile(
    r"<(?:Step|Tab|Accordion|Card)\s+title=[\"']([^\"']+)[\"'][^>]*>",
)
KNOWN_WRAPPER_RE = re.compile(
    r"</?(?:Tip|Note|Warning|Callout|Steps|Tabs|AccordionGroup|CardGroup)\b[^>]*>"
)
PRESENTATION_TAG_RE = re.compile(
    r"</?(?:div|span|button|svg|path|circle|rect|line|text|mark|pre|p)\b[^>]*>",
    re.IGNORECASE,
)
FENCE_OPTIONS_RE = re.compile(r"^(```[A-Za-z0-9_+-]+)[ \t]+[^\n]+$", re.MULTILINE)
OFFICIAL_DOC_LINK_RE = re.compile(
    r"\((?:https://code\.claude\.com)?/docs/ko/"
    r"(?P<path>[a-z0-9%./_-]+)(?P<fragment>#[^)\s]+)?\)"
)
LOCAL_FRAGMENT_LINK_RE = re.compile(
    r"(?<!!)\[(?P<label>[^\]]+)\]\(#(?!doc=)(?P<anchor>[^)]+)\)"
)
HTML_IMAGE_RE = re.compile(r"<img\b(?P<attributes>[^>]*)/?>", re.IGNORECASE)
HTML_ATTRIBUTE_RE = re.compile(r"(?P<name>[a-zA-Z][\w:-]*)=[\"'](?P<value>.*?)[\"']")
DOCUMENTATION_INDEX_RE = re.compile(
    r"\A> ## Documentation Index\n(?:> .*\n)+\n",
)
MARKDOWN_LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\((?P<href>[^)\s]+)(?:\s+[^)]*)?\)")
FENCE_RE = re.compile(r"^\s*(?P<fence>`{3,}|~{3,})")


def _heading_text(fragment: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", "", fragment).split())


def _transform_outside_fences(markdown: str, transform: Any) -> str:
    output: list[str] = []
    fenced = False
    for line in markdown.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            output.append(line)
        else:
            output.append(line if fenced else transform(line))
    return "".join(output)


def normalize_reader_markdown(
    markdown: str,
    *,
    valid_anchors: set[str] | None = None,
    reader_assets: dict[str, str] | None = None,
) -> str:
    """Convert official MDX-flavored Markdown into inert GFM for the local reader."""

    markdown = DOCUMENTATION_INDEX_RE.sub("", markdown)

    def replace_heading(match: re.Match[str]) -> str:
        level = int(match.group(1))
        heading = _heading_text(match.group(3))
        return f'{"#" * level} {heading}'

    normalized = HTML_HEADING_RE.sub(replace_heading, markdown)

    def replace_interactive_component(match: re.Match[str]) -> str:
        source = match.group(0)
        component_name = match.group("name")
        return (
            f"## {component_name} 정적 원본\n\n"
            "> 공식 사이트의 인터랙티브 요소를 실행하지 않고 정적 코드로 보관합니다.\n\n"
            "````jsx\n"
            f"{source}\n"
            "````"
        )

    interactive_components: list[str] = []

    def hold_interactive_component(match: re.Match[str]) -> str:
        interactive_components.append(replace_interactive_component(match))
        return f"@@CLAUDE_MAP_INTERACTIVE_{len(interactive_components) - 1}@@"

    normalized = INTERACTIVE_COMPONENT_RE.sub(hold_interactive_component, normalized)
    normalized = WRAPPER_WITH_TITLE_RE.sub(lambda match: f"\n### {match.group(1)}\n", normalized)
    normalized = re.sub(r"</(?:Step|Tab|Accordion|Card)>", "", normalized)
    normalized = KNOWN_WRAPPER_RE.sub("", normalized)
    normalized = FENCE_OPTIONS_RE.sub(r"\1", normalized)

    if EXECUTABLE_MDX_RE.search(normalized):
        raise ValueError("unsupported executable MDX in mirrored document")

    normalized = PRESENTATION_TAG_RE.sub("", normalized)

    def rewrite_visible_line(line: str) -> str:
        def replace_document_link(match: re.Match[str]) -> str:
            path = match.group("path")
            fragment = match.group("fragment") or ""
            if path in DOCUMENT_ORDER:
                return (
                    f"(#doc={path}"
                    f"{f'&section={fragment[1:]}' if fragment else ''})"
                )
            return f"(https://code.claude.com/docs/ko/{path}{fragment})"

        def replace_local_fragment(match: re.Match[str]) -> str:
            decoded_anchor = unquote(match.group("anchor"))
            if valid_anchors is None or decoded_anchor in valid_anchors:
                return f"[{match.group('label')}](#{decoded_anchor})"
            return match.group("label")

        def replace_image(match: re.Match[str]) -> str:
            attributes = {
                item.group("name").lower(): item.group("value")
                for item in HTML_ATTRIBUTE_RE.finditer(match.group("attributes"))
            }
            if "dark:block" in attributes.get("classname", "").split():
                return ""
            source = attributes.get("src")
            if not source or reader_assets is None:
                return match.group(0)
            local_path = reader_assets.get(source)
            if not local_path:
                raise ValueError(f"unmirrored reader image: {source}")
            return f"![{attributes.get('alt', '')}]({local_path})"

        line = OFFICIAL_DOC_LINK_RE.sub(replace_document_link, line)
        line = LOCAL_FRAGMENT_LINK_RE.sub(replace_local_fragment, line)
        return HTML_IMAGE_RE.sub(replace_image, line)

    normalized = _transform_outside_fences(normalized, rewrite_visible_line)
    for index, interactive_component in enumerate(interactive_components):
        normalized = normalized.replace(
            f"@@CLAUDE_MAP_INTERACTIVE_{index}@@",
            interactive_component,
        )
    return normalized.strip() + "\n"


def _section_hash(markdown: str) -> str:
    return hashlib.sha256(markdown.encode("utf-8")).hexdigest()


def verify_mirror_snapshot(
    mirror_dir: Path,
    manifest_path: Path,
    corpus: list[NormalizedDocument],
) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files = manifest.get("files", {})
    expected_ids = set(DOCUMENT_ORDER)
    expected_filenames = {f"{document_id}.md" for document_id in expected_ids}
    if (
        manifest.get("document_count") != 11
        or manifest.get("language") != "ko"
        or set(files) != expected_filenames
    ):
        raise ValueError("mirror manifest boundary mismatch")

    documents = {document.id: document for document in corpus}
    if set(documents) != expected_ids:
        raise ValueError("mirror corpus boundary mismatch")
    for filename, metadata in files.items():
        document_id = filename.removesuffix(".md")
        document = documents[document_id]
        path = mirror_dir / filename
        if not path.is_file():
            raise ValueError(f"mirror file missing: {filename}")
        actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual_hash != metadata.get("sha256"):
            raise ValueError(f"mirror hash mismatch: {filename}")
        if metadata.get("language") != "ko":
            raise ValueError(f"mirror language mismatch: {filename}")
        if metadata.get("original_url") != document.canonical_url:
            raise ValueError(f"mirror URL mismatch: {filename}")
        if actual_hash != document.markdown_sha256:
            raise ValueError(f"reader snapshot hash mismatch: {filename}")


def build_reader_catalog(
    corpus: list[NormalizedDocument],
    *,
    mirror_commit: str,
    mirror_updated_at: str,
    reader_assets: dict[str, str] | None = None,
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    by_id = {document.id: document for document in corpus}
    if set(by_id) != set(DOCUMENT_ORDER):
        missing = sorted(set(DOCUMENT_ORDER) - set(by_id))
        extra = sorted(set(by_id) - set(DOCUMENT_ORDER))
        raise ValueError(f"reader corpus boundary mismatch: missing={missing}, extra={extra}")

    documents: dict[str, dict[str, Any]] = {}
    summaries: list[dict[str, Any]] = []
    for document_id in DOCUMENT_ORDER:
        document = by_id[document_id]
        toc = [
            {
                "id": section.source_anchor or section.id,
                "source_id": section.id,
                "heading": section.heading,
                "level": section.level,
            }
            for section in document.sections
        ]
        sections = [
            {
                "id": section.id,
                "anchor": section.source_anchor or section.id,
                "heading": section.heading,
                "level": section.level,
                "sha256": _section_hash(section.markdown),
            }
            for section in document.sections
        ]
        payload = {
            "id": document.id,
            "title": document.title,
            "category": document.category,
            "official_url": document.canonical_url,
            "mirror_commit": mirror_commit,
            "mirror_updated_at": mirror_updated_at,
            "markdown_sha256": document.markdown_sha256,
            "visual_id": f"doc-{document.id}",
            "toc": toc,
            "sections": sections,
            "markdown": normalize_reader_markdown(
                document.markdown,
                valid_anchors={item["id"] for item in toc},
                reader_assets=reader_assets,
            ),
        }
        documents[document.id] = payload
        summaries.append(
            {
                "id": document.id,
                "title": document.title,
                "category": document.category,
                "official_url": document.canonical_url,
                "data_path": f"data/docs/{document.id}.json",
                "visual_id": payload["visual_id"],
            }
        )

    groups = [
        {
            "id": "core-concepts",
            "title": "핵심 개념",
            "count": 5,
            "document_ids": list(DOCUMENT_ORDER[:5]),
        },
        {
            "id": "using-claude-code",
            "title": "Claude Code 사용하기",
            "count": 6,
            "document_ids": list(DOCUMENT_ORDER[5:]),
        },
    ]
    catalog = {
        "count": 11,
        "mirror": {
            "repository": "krnomad/claude-code-docs",
            "commit": mirror_commit,
            "updated_at": mirror_updated_at,
            "status": "local",
        },
        "groups": groups,
        "documents": summaries,
    }
    return catalog, documents


def _visible_markdown_lines(markdown: str) -> list[str]:
    visible: list[str] = []
    fence_character: str | None = None
    fence_length = 0
    for line in markdown.splitlines():
        match = FENCE_RE.match(line)
        if match:
            marker = match.group("fence")
            if fence_character is None:
                fence_character = marker[0]
                fence_length = len(marker)
            elif marker[0] == fence_character and len(marker) >= fence_length:
                fence_character = None
                fence_length = 0
            continue
        if fence_character is None:
            visible.append(line)
    return visible


def audit_reader_links(documents: dict[str, dict[str, Any]]) -> dict[str, Any]:
    valid_sections = {
        document_id: {item["id"] for item in document["toc"]}
        for document_id, document in documents.items()
    }
    report: dict[str, Any] = {
        "documents": len(documents),
        "links": 0,
        "internal_document_links": 0,
        "local_section_links": 0,
        "external_official_links": 0,
        "other_external_links": 0,
        "invalid": [],
    }
    for document_id, document in documents.items():
        for line in _visible_markdown_lines(document["markdown"]):
            for match in MARKDOWN_LINK_RE.finditer(line):
                href = match.group("href")
                report["links"] += 1
                if href.startswith("#doc="):
                    report["internal_document_links"] += 1
                    params = parse_qs(href[1:])
                    target = params.get("doc", [""])[0]
                    section = unquote(params.get("section", [""])[0])
                    if target not in documents:
                        report["invalid"].append(
                            {"document": document_id, "href": href, "reason": "unknown document"}
                        )
                    elif section and section not in valid_sections[target]:
                        report["invalid"].append(
                            {"document": document_id, "href": href, "reason": "unknown section"}
                        )
                elif href.startswith("#"):
                    report["local_section_links"] += 1
                    if unquote(href[1:]) not in valid_sections[document_id]:
                        report["invalid"].append(
                            {
                                "document": document_id,
                                "href": href,
                                "reason": "unknown local section",
                            }
                        )
                elif href.startswith("https://code.claude.com/docs/"):
                    report["external_official_links"] += 1
                elif href.startswith(("https://", "http://", "mailto:")):
                    report["other_external_links"] += 1
                else:
                    report["invalid"].append(
                        {"document": document_id, "href": href, "reason": "relative URL"}
                    )
    return report


def load_reader_assets(manifest_path: Path, public_root: Path) -> dict[str, str]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assets = manifest.get("assets", {})
    if manifest.get("count") != len(assets):
        raise ValueError("reader asset manifest count mismatch")
    public_root = public_root.resolve()
    resolved: dict[str, str] = {}
    for source_url, metadata in assets.items():
        relative_path = metadata.get("path", "")
        asset_path = (public_root / relative_path).resolve()
        if not asset_path.is_relative_to(public_root) or not asset_path.is_file():
            raise ValueError(f"reader asset missing: {relative_path}")
        actual_hash = hashlib.sha256(asset_path.read_bytes()).hexdigest()
        if actual_hash != metadata.get("sha256"):
            raise ValueError(f"reader asset hash mismatch: {relative_path}")
        resolved[source_url] = relative_path
    return resolved


def write_reader_data(
    output: Path,
    catalog: dict[str, Any],
    documents: dict[str, dict[str, Any]],
) -> None:
    link_report = audit_reader_links(documents)
    if link_report["invalid"]:
        raise ValueError(f"invalid reader links: {link_report['invalid']}")
    output.mkdir(parents=True, exist_ok=True)
    (output / "index.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    for document_id in DOCUMENT_ORDER:
        (output / f"{document_id}.json").write_text(
            json.dumps(documents[document_id], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    (output / "link-report.json").write_text(
        json.dumps(link_report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
