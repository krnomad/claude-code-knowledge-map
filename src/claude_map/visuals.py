# ruff: noqa: E501

import hashlib
import html
import json
from pathlib import Path
from typing import Any, Literal

import yaml
from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, Field, model_validator

from claude_map.models import NormalizedDocument

KOREAN_FONT_CANDIDATES = (
    Path("/System/Library/Fonts/AppleSDGothicNeo.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
)


class VisualNode(BaseModel):
    id: str
    label: str
    detail: str


class VisualEdge(BaseModel):
    source: str
    target: str
    label: str = ""


class VisualSourceRef(BaseModel):
    document_id: str
    section_id: str
    source_hash: str = "auto"


class VisualSpec(BaseModel):
    id: str
    title: str
    kind: Literal["document", "cluster"]
    description: str
    nodes: list[VisualNode] = Field(min_length=3, max_length=7)
    edges: list[VisualEdge]
    source_refs: list[VisualSourceRef] = Field(min_length=1)
    alt_text: str
    caption: str

    @model_validator(mode="after")
    def validate_edges(self) -> "VisualSpec":
        node_ids = {node.id for node in self.nodes}
        for edge in self.edges:
            if edge.source not in node_ids or edge.target not in node_ids:
                raise ValueError(f"{self.id}: edge references an unknown node")
        return self


def load_visual_specs(root: Path) -> list[VisualSpec]:
    specs = [
        VisualSpec.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        for path in sorted(root.glob("*/*.yaml"))
    ]
    ids = [spec.id for spec in specs]
    if len(ids) != len(set(ids)):
        raise ValueError("visual spec IDs must be unique")
    return sorted(specs, key=lambda spec: spec.id)


def _source_hash(markdown: str) -> str:
    return hashlib.sha256(markdown.encode("utf-8")).hexdigest()


def stamp_visual_source_hashes(root: Path, corpus: list[NormalizedDocument]) -> None:
    section_lookup = {
        (document.id, section.id): section
        for document in corpus
        for section in document.sections
    }
    for path in sorted(root.glob("*/*.yaml")):
        payload = yaml.safe_load(path.read_text(encoding="utf-8"))
        text = path.read_text(encoding="utf-8")
        for source in payload["source_refs"]:
            section = section_lookup.get((source["document_id"], source["section_id"]))
            if section is None:
                raise ValueError(
                    f"{path.stem}: unresolved section "
                    f"{source['document_id']}/{source['section_id']}"
                )
            actual_hash = _source_hash(section.markdown)
            old_hash = source.get("source_hash", "auto")
            text = text.replace(
                f"source_hash: {old_hash}",
                f"source_hash: {actual_hash}",
                1,
            )
        path.write_text(text, encoding="utf-8")


def _visual_svg(spec: VisualSpec, resolved_sources: list[dict[str, str]]) -> str:
    width = 1600
    height = 900
    node_width = 360
    node_height = 154
    positions = [
        (110, 210),
        (620, 112),
        (1130, 210),
        (1130, 540),
        (620, 634),
        (110, 540),
        (620, 373),
    ]
    placed = {
        node.id: (*positions[index], node)
        for index, node in enumerate(spec.nodes)
    }
    lines: list[str] = []
    for edge in spec.edges:
        source_x, source_y, _ = placed[edge.source]
        target_x, target_y, _ = placed[edge.target]
        x1 = source_x + node_width / 2
        y1 = source_y + node_height / 2
        x2 = target_x + node_width / 2
        y2 = target_y + node_height / 2
        lines.append(
            f'<path d="M {x1:.0f} {y1:.0f} L {x2:.0f} {y2:.0f}" '
            'stroke="#51b7c5" stroke-width="4" stroke-dasharray="10 10" '
            'marker-end="url(#arrow)" opacity=".72"/>'
        )

    cards: list[str] = []
    for index, node in enumerate(spec.nodes):
        x, y, _ = placed[node.id]
        accent = "#ef8d5a" if index == 0 else "#51b7c5"
        cards.append(
            f'<g transform="translate({x} {y})">'
            f'<rect width="{node_width}" height="{node_height}" rx="14" '
            'fill="#f4efe4" stroke="#24313a" stroke-width="3"/>'
            f'<rect width="10" height="{node_height}" rx="5" fill="{accent}"/>'
            f'<text x="34" y="52" font-size="27" font-weight="700" '
            'font-family="Noto Sans KR, Apple SD Gothic Neo, sans-serif" fill="#17201d">'
            f"{html.escape(node.label)}</text>"
            f'<text x="34" y="94" font-size="18" '
            'font-family="Noto Sans KR, Apple SD Gothic Neo, sans-serif" fill="#59635f">'
            f"{html.escape(node.detail[:31])}</text>"
            f'<text x="34" y="124" font-size="18" '
            'font-family="Noto Sans KR, Apple SD Gothic Neo, sans-serif" fill="#59635f">'
            f"{html.escape(node.detail[31:62])}</text>"
            "</g>"
        )

    source_label = " · ".join(
        f"{source['document_id']}/{source['section_id']}" for source in resolved_sources[:3]
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">  <!-- noqa: E501 -->
  <title id="title">{html.escape(spec.title)}</title>
  <desc id="desc">{html.escape(spec.alt_text)}</desc>
  <defs>
    <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="#657079" stroke-width="1" opacity=".13"/>
    </pattern>
    <marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto">
      <path d="M0,0 L0,6 L9,3 z" fill="#51b7c5"/>
    </marker>
  </defs>
  <rect width="1600" height="900" fill="#17222b"/>
  <rect width="1600" height="900" fill="url(#grid)"/>
  <text x="80" y="72" font-size="18" letter-spacing="4" font-family="IBM Plex Mono, monospace" fill="#51b7c5">CLAUDE CODE · TECHNICAL ATLAS</text>  <!-- noqa: E501 -->
  <text x="80" y="128" font-size="42" font-weight="800" font-family="Noto Sans KR, Apple SD Gothic Neo, sans-serif" fill="#f4efe4">{html.escape(spec.title)}</text>  <!-- noqa: E501 -->
  <text x="80" y="166" font-size="20" font-family="Noto Sans KR, Apple SD Gothic Neo, sans-serif" fill="#aeb9bd">{html.escape(spec.description[:90])}</text>  <!-- noqa: E501 -->
  <g>{''.join(lines)}</g>
  <g>{''.join(cards)}</g>
  <text x="80" y="850" font-size="15" font-family="IBM Plex Mono, monospace" fill="#8fa0a6">문서 기반 재구성 · {html.escape(source_label)}</text>  <!-- noqa: E501 -->
</svg>
"""


def _font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in KOREAN_FONT_CANDIDATES:
        if path.exists():
            if "NotoSansCJK-Bold" in path.name and not bold:
                continue
            index = 1 if path.name.startswith("NotoSansCJK") else 7 if bold else 0
            return ImageFont.truetype(str(path), size=size, index=index)
    raise RuntimeError(
        "Korean font not found; install fonts-noto-cjk before building atlas PNGs"
    )


def _draw_png(spec: VisualSpec, output: Path) -> None:
    image = Image.new("RGB", (1600, 900), "#17222b")
    draw = ImageDraw.Draw(image)
    for x in range(0, 1601, 32):
        draw.line((x, 0, x, 900), fill="#25323b", width=1)
    for y in range(0, 901, 32):
        draw.line((0, y, 1600, y), fill="#25323b", width=1)

    title_font = _font(42, bold=True)
    label_font = _font(27, bold=True)
    detail_font = _font(18)
    mono_font = _font(16)
    draw.text((80, 52), "CLAUDE CODE · TECHNICAL ATLAS", font=mono_font, fill="#51b7c5")
    draw.text((80, 98), spec.title, font=title_font, fill="#f4efe4")
    draw.text((80, 154), spec.description[:90], font=detail_font, fill="#aeb9bd")

    node_width = 360
    node_height = 154
    positions = [
        (110, 210),
        (620, 112),
        (1130, 210),
        (1130, 540),
        (620, 634),
        (110, 540),
        (620, 373),
    ]
    placed = {node.id: positions[index] for index, node in enumerate(spec.nodes)}
    for edge in spec.edges:
        source_x, source_y = placed[edge.source]
        target_x, target_y = placed[edge.target]
        draw.line(
            (
                source_x + node_width // 2,
                source_y + node_height // 2,
                target_x + node_width // 2,
                target_y + node_height // 2,
            ),
            fill="#51b7c5",
            width=4,
        )
    for index, node in enumerate(spec.nodes):
        x, y = placed[node.id]
        draw.rounded_rectangle(
            (x, y, x + node_width, y + node_height),
            radius=14,
            fill="#f4efe4",
            outline="#24313a",
            width=3,
        )
        draw.rounded_rectangle(
            (x, y, x + 10, y + node_height),
            radius=5,
            fill="#ef8d5a" if index == 0 else "#51b7c5",
        )
        draw.text((x + 34, y + 24), node.label, font=label_font, fill="#17201d")
        detail = node.detail
        draw.text((x + 34, y + 78), detail[:31], font=detail_font, fill="#59635f")
        draw.text((x + 34, y + 108), detail[31:62], font=detail_font, fill="#59635f")
    draw.text((80, 830), "문서 기반 재구성", font=detail_font, fill="#8fa0a6")
    image.save(output, format="PNG", optimize=True)


def build_visual_assets(
    specs: list[VisualSpec],
    corpus: list[NormalizedDocument],
    output: Path,
) -> dict[str, Any]:
    documents = {document.id: document for document in corpus}
    section_lookup = {
        (document.id, section.id): section
        for document in corpus
        for section in document.sections
    }
    svg_dir = output / "svg"
    png_dir = output / "png"
    svg_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)

    visual_entries: list[dict[str, Any]] = []
    stale_count = 0
    for spec in specs:
        resolved_sources: list[dict[str, str]] = []
        stale = False
        for source in spec.source_refs:
            if source.document_id not in documents:
                raise ValueError(f"{spec.id}: unknown document {source.document_id}")
            section = section_lookup.get((source.document_id, source.section_id))
            if section is None:
                raise ValueError(
                    f"{spec.id}: unresolved section {source.document_id}/{source.section_id}"
                )
            actual_hash = _source_hash(section.markdown)
            if source.source_hash not in {"", "auto", actual_hash}:
                stale = True
            resolved_sources.append(
                {
                    "document_id": source.document_id,
                    "section_id": source.section_id,
                    "anchor": section.source_anchor or section.id,
                    "sha256": actual_hash,
                }
            )
        if stale:
            stale_count += 1

        svg = _visual_svg(spec, resolved_sources)
        svg_path = svg_dir / f"{spec.id}.svg"
        png_path = png_dir / f"{spec.id}.png"
        svg_path.write_text(svg, encoding="utf-8")
        _draw_png(spec, png_path)
        visual_entries.append(
            {
                "id": spec.id,
                "title": spec.title,
                "kind": spec.kind,
                "description": spec.description,
                "alt_text": spec.alt_text,
                "caption": spec.caption,
                "status": "stale" if stale else "current",
                "svg_path": f"visuals/svg/{spec.id}.svg",
                "png_path": f"visuals/png/{spec.id}.png",
                "source_refs": resolved_sources,
            }
        )

    manifest = {
        "count": len(visual_entries),
        "document_count": sum(item["kind"] == "document" for item in visual_entries),
        "cluster_count": sum(item["kind"] == "cluster" for item in visual_entries),
        "stale_count": stale_count,
        "visuals": visual_entries,
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    if stale_count:
        raise ValueError(f"{stale_count} visual specs are stale")
    return manifest
