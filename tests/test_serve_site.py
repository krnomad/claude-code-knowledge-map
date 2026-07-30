from pathlib import Path

import pytest

from scripts.serve_site import resolve_request_path


def test_spa_route_falls_back_to_index(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<h1>map</h1>", encoding="utf-8")

    assert resolve_request_path(tmp_path, "/concept/context-memory") == tmp_path / "index.html"


def test_existing_asset_is_resolved_inside_site_root(tmp_path: Path) -> None:
    asset = tmp_path / "assets" / "app.js"
    asset.parent.mkdir()
    asset.write_text("export {};", encoding="utf-8")

    assert resolve_request_path(tmp_path, "/assets/app.js") == asset


def test_path_traversal_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<h1>map</h1>", encoding="utf-8")

    with pytest.raises(ValueError, match="outside"):
        resolve_request_path(tmp_path, "/../secret.txt")
