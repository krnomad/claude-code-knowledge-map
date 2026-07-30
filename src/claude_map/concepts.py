import json
from pathlib import Path

import yaml

from claude_map.models import (
    ConceptMapModel,
    NormalizedDocument,
    ValidationIssue,
)


def load_concepts(path: Path) -> ConceptMapModel:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    return ConceptMapModel.model_validate(payload)


def load_corpus(path: Path) -> list[NormalizedDocument]:
    return [
        NormalizedDocument.model_validate(
            json.loads(document_path.read_text(encoding="utf-8"))
        )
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
            section_ids = (
                {section.id for section in document.sections} if document else set()
            )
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

