from pathlib import Path

from claude_map.concepts import (
    build_frontend_payload,
    load_concepts,
    load_corpus,
)

FIXED_TIME = "2026-07-30T00:00:00Z"


def test_frontend_payload_is_deterministic() -> None:
    corpus = load_corpus(Path("data/normalized/json"))
    concepts = load_concepts(Path("content/concepts.yaml"))

    first = build_frontend_payload(concepts, corpus, generated_at=FIXED_TIME)
    second = build_frontend_payload(
        concepts,
        list(reversed(corpus)),
        generated_at=FIXED_TIME,
    )

    assert first.model_dump(mode="json") == second.model_dump(mode="json")
    assert first.source_count == 11
    assert len(first.clusters) == 5
    assert all(
        source.url.startswith("https://code.claude.com/docs/ko/")
        for cluster in first.clusters
        for source in cluster.sources
    )


def test_frontend_sources_resolve_to_official_section_anchors() -> None:
    corpus = load_corpus(Path("data/normalized/json"))
    concepts = load_concepts(Path("content/concepts.yaml"))

    payload = build_frontend_payload(concepts, corpus, generated_at=FIXED_TIME)
    agent_loop = payload.clusters[0].sources[0]

    assert agent_loop.title == "Claude Code의 작동 방식"
    assert agent_loop.section_heading == "에이전트 루프"
    assert agent_loop.url.endswith("#the-agentic-loop")
