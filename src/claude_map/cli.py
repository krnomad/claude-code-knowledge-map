import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from claude_map.concepts import (
    build_frontend_payload,
    load_concepts,
    load_corpus,
    write_frontend_payload,
)
from claude_map.manifest import load_manifest
from claude_map.models import CrawlReport
from claude_map.pipeline import run_crawl


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="claude-map")
    commands = parser.add_subparsers(dest="command", required=True)

    crawl = commands.add_parser("crawl")
    crawl.add_argument("--manifest", type=Path, required=True)
    crawl.add_argument("--output", type=Path, required=True)

    validate = commands.add_parser("validate")
    validate.add_argument("--manifest", type=Path, required=True)
    validate.add_argument("--output", type=Path, required=True)

    build_data = commands.add_parser("build-data")
    build_data.add_argument("--corpus", type=Path, required=True)
    build_data.add_argument("--concepts", type=Path, required=True)
    build_data.add_argument("--output", type=Path, required=True)
    return parser


def main() -> None:
    arguments = build_parser().parse_args()
    if arguments.command == "crawl":
        report = run_crawl(arguments.manifest, arguments.output)
        print(arguments.output / "crawl-report.json")
        raise SystemExit(0 if report.valid else 1)

    if arguments.command == "build-data":
        payload = build_frontend_payload(
            load_concepts(arguments.concepts),
            load_corpus(arguments.corpus),
            generated_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        )
        write_frontend_payload(arguments.output, payload)
        print(arguments.output)
        return

    manifest = load_manifest(arguments.manifest)
    report_path = arguments.output / "crawl-report.json"
    report = CrawlReport.model_validate(json.loads(report_path.read_text(encoding="utf-8")))
    if report.expected_documents != len(manifest.documents) or not report.valid:
        raise SystemExit(1)
    print(
        f"{report.expected_documents} documents, "
        f"{report.successful_html} HTML, "
        f"{report.successful_markdown} Markdown"
    )


if __name__ == "__main__":
    main()
