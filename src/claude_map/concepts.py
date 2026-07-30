import json
from pathlib import Path

import yaml

from claude_map.models import (
    ConceptMapModel,
    ConceptMapPayload,
    DocumentSummary,
    FrontendCluster,
    NormalizedDocument,
    ResolvedSource,
    ValidationIssue,
)

DOCUMENT_ORDER = (
    "how-claude-code-works",
    "features-overview",
    "claude-directory",
    "context-window",
    "prompt-caching",
    "memory",
    "permission-modes",
    "sessions",
    "common-workflows",
    "prompt-library",
    "best-practices",
)


def load_concepts(path: Path) -> ConceptMapModel:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    return ConceptMapModel.model_validate(payload)


def load_corpus(path: Path) -> list[NormalizedDocument]:
    return [
        NormalizedDocument.model_validate(json.loads(document_path.read_text(encoding="utf-8")))
        for document_path in sorted(path.glob("*.json"))
    ]


def validate_concepts(
    model: ConceptMapModel,
    corpus: list[NormalizedDocument],
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    documents = {document.id: document for document in corpus}
    cluster_ids = {cluster.id for cluster in model.clusters}

    for cluster in model.clusters:
        known_keywords: set[str] = set()
        for keyword in cluster.keywords:
            normalized = keyword.casefold()
            if normalized in known_keywords:
                issues.append(
                    ValidationIssue(
                        code="duplicate-keyword",
                        message=f"{cluster.id}: duplicate keyword {keyword}",
                    )
                )
            known_keywords.add(normalized)

        for related_id in cluster.related_concept_ids:
            if related_id not in cluster_ids:
                issues.append(
                    ValidationIssue(
                        code="unresolved-related-concept",
                        message=f"{cluster.id}: unknown related concept {related_id}",
                    )
                )
            elif related_id == cluster.id:
                issues.append(
                    ValidationIssue(
                        code="self-related-concept",
                        message=f"{cluster.id}: concept cannot relate to itself",
                    )
                )

        for source_ref in cluster.source_refs:
            document = documents.get(source_ref.document_id)
            section_ids = {section.id for section in document.sections} if document else set()
            if source_ref.section_id not in section_ids:
                issues.append(
                    ValidationIssue(
                        code="unresolved-source",
                        message=(
                            f"{cluster.id}: unresolved source "
                            f"{source_ref.document_id}/{source_ref.section_id}"
                        ),
                    )
                )
    return issues


def build_frontend_payload(
    model: ConceptMapModel,
    corpus: list[NormalizedDocument],
    *,
    generated_at: str,
) -> ConceptMapPayload:
    issues = validate_concepts(model, corpus)
    if issues:
        messages = "; ".join(issue.message for issue in issues)
        raise ValueError(f"concept validation failed: {messages}")

    document_order = {document_id: index for index, document_id in enumerate(DOCUMENT_ORDER)}
    cluster_order = {cluster.id: index for index, cluster in enumerate(model.clusters)}
    documents = {document.id: document for document in corpus}
    section_order = {
        (document.id, section.id): index
        for document in corpus
        for index, section in enumerate(document.sections)
    }

    clusters: list[FrontendCluster] = []
    for cluster in model.clusters:
        sources: list[ResolvedSource] = []
        for source_ref in cluster.source_refs:
            document = documents[source_ref.document_id]
            section = next(item for item in document.sections if item.id == source_ref.section_id)
            fragment = f"#{section.source_anchor}" if section.source_anchor else ""
            sources.append(
                ResolvedSource(
                    document_id=document.id,
                    section_id=section.id,
                    title=document.title,
                    section_heading=section.heading,
                    url=f"{document.canonical_url}{fragment}",
                )
            )
        sources.sort(
            key=lambda source: (
                document_order[source.document_id],
                section_order[(source.document_id, source.section_id)],
            )
        )
        clusters.append(
            FrontendCluster(
                **cluster.model_dump(exclude={"source_refs", "keywords", "related_concept_ids"}),
                keywords=sorted(cluster.keywords, key=str.casefold),
                related_concept_ids=sorted(
                    cluster.related_concept_ids,
                    key=cluster_order.__getitem__,
                ),
                sources=sources,
            )
        )

    ordered_documents = sorted(
        corpus,
        key=lambda document: document_order[document.id],
    )
    return ConceptMapPayload(
        generated_at=generated_at,
        source_count=len(corpus),
        title=model.title,
        description=model.description,
        clusters=clusters,
        documents=[
            DocumentSummary(
                id=document.id,
                title=document.title,
                category=document.category,
                url=document.canonical_url,
            )
            for document in ordered_documents
        ],
    )


def write_frontend_payload(path: Path, payload: ConceptMapPayload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            payload.model_dump(mode="json"),
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
