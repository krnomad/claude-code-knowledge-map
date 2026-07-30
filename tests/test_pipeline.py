from collections.abc import Callable
from pathlib import Path

import pytest

from claude_map.manifest import load_manifest
from claude_map.models import CapturedResponse, Manifest
from claude_map.pipeline import CrawlIncompleteError, run_crawl

FetchRunner = Callable[[tuple[str, ...]], list[CapturedResponse]]


@pytest.fixture
def manifest() -> Manifest:
    return load_manifest(Path("config/documents.yaml"))


def complete_fetch_runner(manifest: Manifest) -> FetchRunner:
    specs_by_url = {
        url: document
        for document in manifest.documents
        for url in (document.url, document.markdown_url)
    }

    def run(urls: tuple[str, ...]) -> list[CapturedResponse]:
        responses: list[CapturedResponse] = []
        for url in urls:
            spec = specs_by_url[url]
            is_markdown = url.endswith(".md")
            body = (
                f"# {spec.title}\n\n## 개요\n\n{spec.title}의 핵심 내용입니다.\n"
                if is_markdown
                else (
                    "<html><body><main>"
                    f"<h1>{spec.title}</h1><h2>개요</h2>"
                    f"<p>{spec.title}의 핵심 내용입니다.</p>"
                    "</main></body></html>"
                )
            )
            responses.append(
                CapturedResponse.from_body(
                    url=url,
                    status=200,
                    content_type="text/markdown" if is_markdown else "text/html",
                    body=body,
                    fetched_at="2026-07-30T00:00:00Z",
                )
            )
        return responses

    return run


def test_pipeline_writes_only_after_complete_validation(
    tmp_path: Path,
    manifest: Manifest,
) -> None:
    report = run_crawl(
        manifest_path=Path("config/documents.yaml"),
        output_root=tmp_path,
        fetch_runner=complete_fetch_runner(manifest),
    )

    assert report.expected_documents == 11
    assert report.successful_html == 11
    assert report.successful_markdown == 11
    assert report.valid is True
    assert len(list((tmp_path / "normalized/json").glob("*.json"))) == 11
    assert len(list((tmp_path / "normalized/markdown").glob("*.md"))) == 11


def test_pipeline_preserves_previous_corpus_on_partial_failure(
    tmp_path: Path,
    manifest: Manifest,
) -> None:
    previous = tmp_path / "normalized/json/sentinel.json"
    previous.parent.mkdir(parents=True)
    previous.write_text('{"valid": true}', encoding="utf-8")
    complete_runner = complete_fetch_runner(manifest)

    def missing_one_markdown(urls: tuple[str, ...]) -> list[CapturedResponse]:
        return complete_runner(urls)[:-1]

    with pytest.raises(CrawlIncompleteError, match="22"):
        run_crawl(
            manifest_path=Path("config/documents.yaml"),
            output_root=tmp_path,
            fetch_runner=missing_one_markdown,
        )

    assert previous.read_text(encoding="utf-8") == '{"valid": true}'


def test_pipeline_fetches_only_manifest_targets(
    tmp_path: Path,
    manifest: Manifest,
) -> None:
    requested: list[str] = []
    complete_runner = complete_fetch_runner(manifest)

    def recording_runner(urls: tuple[str, ...]) -> list[CapturedResponse]:
        requested.extend(urls)
        return complete_runner(urls)

    run_crawl(
        manifest_path=Path("config/documents.yaml"),
        output_root=tmp_path,
        fetch_runner=recording_runner,
    )

    assert requested == list(manifest.target_urls())
