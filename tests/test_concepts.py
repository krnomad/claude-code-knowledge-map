from pathlib import Path

from claude_map.concepts import (
    load_concepts,
    load_corpus,
    validate_concepts,
)
from claude_map.models import SourceRef


def test_all_five_clusters_have_resolvable_evidence() -> None:
    corpus = load_corpus(Path("data/normalized/json"))
    model = load_concepts(Path("content/concepts.yaml"))

    assert [cluster.id for cluster in model.clusters] == [
        "agent-system",
        "context-memory",
        "safety-control",
        "practical-use",
        "extension",
    ]
    assert all(len(cluster.core_questions) == 3 for cluster in model.clusters)
    assert all(cluster.source_refs for cluster in model.clusters)
    assert validate_concepts(model, corpus) == []


def test_invalid_section_reference_is_rejected() -> None:
    corpus = load_corpus(Path("data/normalized/json"))
    model = load_concepts(Path("content/concepts.yaml"))
    model.clusters[0].source_refs[0] = SourceRef(
        document_id="missing-document",
        section_id="missing-section",
    )

    issues = validate_concepts(model, corpus)

    assert issues[0].code == "unresolved-source"


def test_unknown_related_concept_is_rejected() -> None:
    corpus = load_corpus(Path("data/normalized/json"))
    model = load_concepts(Path("content/concepts.yaml"))
    model.clusters[0].related_concept_ids[0] = "missing-concept"

    issues = validate_concepts(model, corpus)

    assert issues[0].code == "unresolved-related-concept"
