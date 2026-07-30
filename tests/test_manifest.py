from pathlib import Path

import pytest

from claude_map.manifest import load_manifest


def test_manifest_has_exact_approved_boundary() -> None:
    manifest = load_manifest(Path("config/documents.yaml"))

    assert len(manifest.documents) == 11
    assert len(set(manifest.target_urls())) == 22
    assert all(
        url.startswith("https://code.claude.com/docs/ko/")
        for url in manifest.target_urls()
    )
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
