import hashlib
import json
import re
from pathlib import Path

import pytest

from claude_map import reader
from claude_map.concepts import load_corpus
from claude_map.reader import (
    build_reader_catalog,
    normalize_reader_markdown,
    verify_mirror_snapshot,
    write_reader_data,
)


def test_reader_catalog_contains_the_fixed_grouped_eleven_documents() -> None:
    catalog, documents = build_reader_catalog(
        load_corpus(Path("data/normalized/json")),
        mirror_commit="0123456789abcdef",
        mirror_updated_at="2026-07-31T00:00:00Z",
    )

    assert len(documents) == 11
    assert [group["count"] for group in catalog["groups"]] == [5, 6]
    assert catalog["mirror"]["commit"] == "0123456789abcdef"
    assert documents["memory"]["visual_id"] == "doc-memory"
    assert documents["memory"]["toc"][0] == {
        "id": "claude-md-vs-auto-memory",
        "source_id": "7b23b60755f2",
        "heading": "CLAUDE.md vs 자동 메모리",
        "level": 2,
    }


def test_reader_markdown_rejects_executable_mdx() -> None:
    with pytest.raises(ValueError, match="unsupported executable MDX"):
        normalize_reader_markdown("# 문서\n\n<Component value={dangerous()} />")


def test_reader_markdown_keeps_gfm_and_stable_heading_anchors() -> None:
    normalized = normalize_reader_markdown(
        "# 제목\n\n<h2 id=\"fixed-anchor\">표와 코드</h2>\n\n"
        "| 이름 | 값 |\n| --- | --- |\n| mode | plan |\n\n```sh\nclaude --continue\n```\n"
    )

    assert "## 표와 코드" in normalized
    assert '<a id="fixed-anchor"></a>' not in normalized
    assert "| 이름 | 값 |" in normalized
    assert "```sh\nclaude --continue\n```" in normalized


def test_reader_markdown_localizes_only_the_fixed_library_and_embeds_local_assets() -> None:
    remote_image = "https://mintcdn.com/claude-code/images/agent-loop.svg?fit=max"
    normalized = normalize_reader_markdown(
        "# 문서\n\n"
        "[보관 문서](/docs/ko/memory#claude-md-vs-auto-memory)\n\n"
        "[범위 밖 문서](/docs/ko/model-config#setting-your-model)\n\n"
        "[`/memory`](#view-and-edit-with-%2Fmemory)\n\n"
        "[사라진 인터랙티브 앵커](#ce-claude-md)\n\n"
        f'<img src="{remote_image}" alt="에이전트 루프" />',
        valid_anchors={"view-and-edit-with-/memory"},
        reader_assets={remote_image: "data/docs/assets/agent-loop.svg"},
    )

    assert "[보관 문서](#doc=memory&section=claude-md-vs-auto-memory)" in normalized
    assert (
        "[범위 밖 문서](https://code.claude.com/docs/ko/"
        "model-config#setting-your-model)" in normalized
    )
    assert "[`/memory`](#view-and-edit-with-/memory)" in normalized
    assert "[사라진 인터랙티브 앵커]" not in normalized
    assert "사라진 인터랙티브 앵커" in normalized
    assert "![에이전트 루프](data/docs/assets/agent-loop.svg)" in normalized
    assert "mintcdn.com" not in normalized


def test_reader_markdown_uses_one_theme_neutral_copy_of_a_paired_diagram() -> None:
    light_image = "https://mintcdn.com/claude-code/images/prefix.svg"
    dark_image = "https://mintcdn.com/claude-code/images/prefix-dark.svg"
    normalized = normalize_reader_markdown(
        "# 문서\n\n"
        f'<img src="{light_image}" alt="캐시 접두사" />\n'
        f'<img className="hidden dark:block" src="{dark_image}" alt="캐시 접두사" />',
        reader_assets={
            light_image: "data/docs/assets/prefix.svg",
            dark_image: "data/docs/assets/prefix-dark.svg",
        },
    )

    assert normalized.count("![캐시 접두사]") == 1
    assert "prefix-dark.svg" not in normalized


def test_write_reader_data_produces_local_json_without_runtime_remote_dependencies(
    tmp_path: Path,
) -> None:
    catalog, documents = build_reader_catalog(
        load_corpus(Path("data/normalized/json")),
        mirror_commit="0123456789abcdef",
        mirror_updated_at="2026-07-31T00:00:00Z",
    )

    write_reader_data(tmp_path, catalog, documents)

    index = json.loads((tmp_path / "index.json").read_text(encoding="utf-8"))
    memory = json.loads((tmp_path / "memory.json").read_text(encoding="utf-8"))
    assert index["documents"][5]["data_path"] == "data/docs/memory.json"
    assert "raw.githubusercontent.com" not in json.dumps(memory)
    assert memory["official_url"].startswith("https://code.claude.com/docs/ko/")
    assert memory["markdown"].startswith("# Claude가 프로젝트를 기억하는 방법")


def test_all_eleven_reader_documents_have_a_valid_local_link_graph() -> None:
    corpus = load_corpus(Path("data/normalized/json"))
    remote_images = {
        url
        for document in corpus
        for url in re.findall(r'<img\b[^>]*\bsrc=["\']([^"\']+)["\']', document.markdown)
    }
    reader_assets = {
        url: f"data/docs/assets/image-{index}.svg"
        for index, url in enumerate(sorted(remote_images), start=1)
    }

    _, documents = build_reader_catalog(
        corpus,
        mirror_commit="0123456789abcdef",
        mirror_updated_at="2026-07-31T00:00:00Z",
        reader_assets=reader_assets,
    )
    report = reader.audit_reader_links(documents)

    assert len(reader_assets) == 5
    assert report["documents"] == 11
    assert report["internal_document_links"] > 0
    assert report["external_official_links"] > 0
    assert report["invalid"] == []
    assert "mintcdn.com" not in json.dumps(documents)


def test_reader_asset_manifest_rejects_missing_or_tampered_local_images(tmp_path: Path) -> None:
    public_root = tmp_path / "public"
    asset_path = public_root / "data/docs/assets/agent-loop.svg"
    asset_path.parent.mkdir(parents=True)
    asset_path.write_text("<svg><text>에이전트 루프</text></svg>", encoding="utf-8")
    source_url = "https://mintcdn.com/claude-code/images/agent-loop.svg"
    manifest_path = tmp_path / "reader-assets.json"
    manifest_path.write_text(
        json.dumps(
            {
                "count": 1,
                "assets": {
                    source_url: {
                        "path": "data/docs/assets/agent-loop.svg",
                        "sha256": hashlib.sha256(asset_path.read_bytes()).hexdigest(),
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    assert reader.load_reader_assets(manifest_path, public_root) == {
        source_url: "data/docs/assets/agent-loop.svg"
    }
    asset_path.write_text("<svg>변조됨</svg>", encoding="utf-8")
    with pytest.raises(ValueError, match="asset hash mismatch"):
        reader.load_reader_assets(manifest_path, public_root)


def test_mirror_verification_rejects_a_tampered_document(tmp_path: Path) -> None:
    corpus = load_corpus(Path("data/normalized/json"))
    files = {}
    for document in corpus:
        filename = f"{document.id}.md"
        (tmp_path / filename).write_text(document.markdown, encoding="utf-8")
        files[filename] = {
            "id": document.id,
            "language": "ko",
            "original_url": document.canonical_url,
            "sha256": document.markdown_sha256,
        }
    manifest_path = tmp_path / "docs_manifest.json"
    manifest_path.write_text(
        json.dumps({"document_count": 11, "language": "ko", "files": files}),
        encoding="utf-8",
    )

    verify_mirror_snapshot(tmp_path, manifest_path, corpus)
    (tmp_path / "memory.md").write_text("# 변조됨\n", encoding="utf-8")
    with pytest.raises(ValueError, match="hash mismatch"):
        verify_mirror_snapshot(tmp_path, manifest_path, corpus)
