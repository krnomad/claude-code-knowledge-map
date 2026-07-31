import json
from pathlib import Path

import pytest
from PIL import Image

from claude_map import visuals
from claude_map.concepts import load_corpus
from claude_map.visuals import build_visual_assets, load_visual_specs


def test_visual_specs_cover_eleven_documents_and_five_clusters() -> None:
    specs = load_visual_specs(Path("content/visuals"))

    assert len(specs) == 16
    assert sum(spec.kind == "document" for spec in specs) == 11
    assert sum(spec.kind == "cluster" for spec in specs) == 5
    assert all(3 <= len(spec.nodes) <= 7 for spec in specs)
    assert all(spec.alt_text and spec.caption for spec in specs)
    assert all(
        source.source_hash != "auto"
        for spec in specs
        for source in spec.source_refs
    )


def test_visual_generation_resolves_sources_and_writes_svg_png_and_manifest(
    tmp_path: Path,
) -> None:
    manifest = build_visual_assets(
        load_visual_specs(Path("content/visuals")),
        load_corpus(Path("data/normalized/json")),
        tmp_path,
    )

    assert manifest["count"] == 16
    assert manifest["stale_count"] == 0
    assert (tmp_path / "svg" / "cluster-context-memory.svg").exists()
    png_path = tmp_path / "png" / "doc-memory.png"
    assert png_path.exists()
    with Image.open(png_path) as image:
        assert image.size == (1600, 900)
    written = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert written["visuals"][0]["source_refs"]


def test_visual_generation_fails_without_a_korean_font(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(visuals, "KOREAN_FONT_CANDIDATES", ())

    with pytest.raises(RuntimeError, match="Korean font"):
        visuals._font(18)
