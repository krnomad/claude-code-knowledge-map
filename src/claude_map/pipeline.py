import json
import os
import shutil
import tempfile
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from claude_map.manifest import load_manifest
from claude_map.models import CapturedResponse, CrawlReport, NormalizedDocument
from claude_map.normalize import normalize_document
from claude_map.spider import run_scrapling

FetchRunner = Callable[[tuple[str, ...]], list[CapturedResponse]]


class CrawlIncompleteError(RuntimeError):
    """Raised when a crawl cannot produce the complete approved corpus."""


def run_crawl(
    manifest_path: Path,
    output_root: Path,
    fetch_runner: FetchRunner = run_scrapling,
) -> CrawlReport:
    manifest = load_manifest(manifest_path)
    target_urls = manifest.target_urls()
    generated_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    responses = fetch_runner(target_urls)

    try:
        indexed = validate_responses(target_urls, responses)
        documents = [
            normalize_document(
                spec=document,
                html=indexed[document.url].body,
                markdown=indexed[document.markdown_url].body,
                fetched_at=max(
                    indexed[document.url].fetched_at,
                    indexed[document.markdown_url].fetched_at,
                ),
            )
            for document in manifest.documents
        ]
    except Exception as error:
        report = build_report(target_urls, responses, generated_at, valid=False)
        output_root.mkdir(parents=True, exist_ok=True)
        write_json(output_root / "crawl-report.failed.json", report.model_dump(mode="json"))
        if isinstance(error, CrawlIncompleteError):
            raise
        raise CrawlIncompleteError(str(error)) from error

    report = build_report(target_urls, responses, generated_at, valid=True)
    stage_and_publish(
        output_root=output_root,
        manifest_payload={
            "generated_at": generated_at,
            "documents": [document.model_dump(mode="json") for document in manifest.documents],
        },
        responses=indexed,
        documents=documents,
        report=report,
    )
    return report


def validate_responses(
    target_urls: tuple[str, ...],
    responses: list[CapturedResponse],
) -> dict[str, CapturedResponse]:
    expected = set(target_urls)
    indexed: dict[str, CapturedResponse] = {}
    for response in responses:
        if response.url not in expected:
            raise CrawlIncompleteError(f"unexpected response URL: {response.url}")
        if response.url in indexed:
            raise CrawlIncompleteError(f"duplicate response URL: {response.url}")
        if response.status != 200:
            raise CrawlIncompleteError(
                f"response status for {response.url} was {response.status}, expected 200"
            )
        if not response.body.strip():
            raise CrawlIncompleteError(f"empty response body: {response.url}")
        indexed[response.url] = response

    if len(indexed) != len(target_urls):
        raise CrawlIncompleteError(
            f"crawl produced {len(indexed)} unique responses; expected {len(target_urls)}"
        )
    return indexed


def build_report(
    target_urls: tuple[str, ...],
    responses: list[CapturedResponse],
    generated_at: str,
    *,
    valid: bool,
) -> CrawlReport:
    expected = set(target_urls)
    successful = {
        response.url
        for response in responses
        if response.url in expected and response.status == 200 and response.body.strip()
    }
    return CrawlReport(
        generated_at=generated_at,
        expected_documents=len(target_urls) // 2,
        expected_responses=len(target_urls),
        successful_html=sum(not url.endswith(".md") for url in successful),
        successful_markdown=sum(url.endswith(".md") for url in successful),
        failed_urls=sorted(expected - successful),
        unexpected_urls=sorted({response.url for response in responses} - expected),
        valid=valid,
    )


def stage_and_publish(
    *,
    output_root: Path,
    manifest_payload: dict,
    responses: dict[str, CapturedResponse],
    documents: list[NormalizedDocument],
    report: CrawlReport,
) -> None:
    output_root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=f".{output_root.name}-stage-",
        dir=output_root.parent,
    ) as temporary:
        stage = Path(temporary)
        for directory in (
            stage / "raw/html",
            stage / "raw/markdown",
            stage / "normalized/json",
            stage / "normalized/markdown",
        ):
            directory.mkdir(parents=True, exist_ok=True)

        for document in documents:
            html_response = responses[document.canonical_url]
            markdown_response = responses[document.markdown_url]
            (stage / "raw/html" / f"{document.id}.html").write_text(
                html_response.body,
                encoding="utf-8",
            )
            (stage / "raw/markdown" / f"{document.id}.md").write_text(
                markdown_response.body,
                encoding="utf-8",
            )
            write_json(
                stage / "normalized/json" / f"{document.id}.json",
                document.model_dump(mode="json"),
            )
            (stage / "normalized/markdown" / f"{document.id}.md").write_text(
                document.markdown,
                encoding="utf-8",
            )

        write_json(stage / "manifest.json", manifest_payload)
        write_json(stage / "crawl-report.json", report.model_dump(mode="json"))
        output_root.mkdir(parents=True, exist_ok=True)
        replace_tree(stage / "raw", output_root / "raw")
        replace_tree(stage / "normalized", output_root / "normalized")
        os.replace(stage / "manifest.json", output_root / "manifest.json")
        os.replace(stage / "crawl-report.json", output_root / "crawl-report.json")


def replace_tree(source: Path, destination: Path) -> None:
    backup = destination.with_name(f".{destination.name}.backup")
    if backup.exists():
        shutil.rmtree(backup)
    if destination.exists():
        os.replace(destination, backup)
    try:
        os.replace(source, destination)
    except Exception:
        if backup.exists():
            os.replace(backup, destination)
        raise
    if backup.exists():
        shutil.rmtree(backup)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
