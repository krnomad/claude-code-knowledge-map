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
from claude_map.reader import (
    build_reader_catalog,
    load_reader_assets,
    verify_mirror_snapshot,
    write_reader_data,
)
from claude_map.visuals import (
    build_visual_assets,
    load_visual_specs,
    stamp_visual_source_hashes,
)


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

    build_reader = commands.add_parser("build-reader")
    build_reader.add_argument("--corpus", type=Path, required=True)
    build_reader.add_argument("--mirror-commit", required=True)
    build_reader.add_argument("--mirror-updated-at", required=True)
    build_reader.add_argument("--asset-manifest", type=Path, required=True)
    build_reader.add_argument("--output", type=Path, required=True)

    build_visuals = commands.add_parser("build-visuals")
    build_visuals.add_argument("--corpus", type=Path, required=True)
    build_visuals.add_argument("--specs", type=Path, required=True)
    build_visuals.add_argument("--output", type=Path, required=True)

    verify_mirror = commands.add_parser("verify-mirror")
    verify_mirror.add_argument("--corpus", type=Path, required=True)
    verify_mirror.add_argument("--mirror-dir", type=Path, required=True)
    verify_mirror.add_argument("--manifest", type=Path, required=True)

    stamp_visuals = commands.add_parser("stamp-visual-hashes")
    stamp_visuals.add_argument("--corpus", type=Path, required=True)
    stamp_visuals.add_argument("--specs", type=Path, required=True)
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

    if arguments.command == "build-reader":
        reader_assets = load_reader_assets(
            arguments.asset_manifest,
            arguments.output.parent.parent,
        )
        catalog, documents = build_reader_catalog(
            load_corpus(arguments.corpus),
            mirror_commit=arguments.mirror_commit,
            mirror_updated_at=arguments.mirror_updated_at,
            reader_assets=reader_assets,
        )
        write_reader_data(arguments.output, catalog, documents)
        print(arguments.output)
        return

    if arguments.command == "build-visuals":
        build_visual_assets(
            load_visual_specs(arguments.specs),
            load_corpus(arguments.corpus),
            arguments.output,
        )
        print(arguments.output)
        return

    if arguments.command == "verify-mirror":
        verify_mirror_snapshot(
            arguments.mirror_dir,
            arguments.manifest,
            load_corpus(arguments.corpus),
        )
        print("11 verified Korean mirror documents")
        return

    if arguments.command == "stamp-visual-hashes":
        stamp_visual_source_hashes(
            arguments.specs,
            load_corpus(arguments.corpus),
        )
        print(arguments.specs)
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
