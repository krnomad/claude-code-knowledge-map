import json
from pathlib import Path

import pytest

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
