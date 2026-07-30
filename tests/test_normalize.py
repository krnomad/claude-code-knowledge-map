from pathlib import Path

import pytest

from claude_map.models import DocumentSpec
from claude_map.normalize import (
    SourceDriftError,
    normalize_document,
    stable_section_id,
)

FIXTURES = Path(__file__).parent / "fixtures"
NOW = "2026-07-30T00:00:00Z"


def fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.fixture
def sample_spec() -> DocumentSpec:
    return DocumentSpec(
        id="how-claude-code-works",
        title="Claude Code의 작동 방식",
        category="core-concepts",
        url="https://code.claude.com/docs/ko/how-claude-code-works",
    )


def test_normalize_preserves_learning_structure(sample_spec: DocumentSpec) -> None:
    document = normalize_document(
        sample_spec,
        fixture_text("how-claude-code-works.html"),
        fixture_text("how-claude-code-works.md"),
        NOW,
    )

    assert document.title == "Claude Code의 작동 방식"
    assert [section.heading for section in document.sections] == [
        "에이전트 루프",
        "도구",
    ]
    assert document.sections[1].code_blocks[0].code == "claude --model opus"
    assert document.sections[1].tables[0].headers == ["범주", "할 수 있는 것"]
    assert len(document.outbound_links) == 1
    assert document.sections[0].id == stable_section_id("how-claude-code-works", ("에이전트 루프",))


def test_normalize_rejects_title_drift(sample_spec: DocumentSpec) -> None:
    markdown = fixture_text("how-claude-code-works.md").replace(
        "# Claude Code의 작동 방식",
        "# 다른 제목",
    )

    with pytest.raises(SourceDriftError, match="title"):
        normalize_document(
            sample_spec,
            fixture_text("how-claude-code-works.html"),
            markdown,
            NOW,
        )


def test_normalize_keeps_navigation_out_of_clean_markdown(
    sample_spec: DocumentSpec,
) -> None:
    document = normalize_document(
        sample_spec,
        fixture_text("how-claude-code-works.html"),
        fixture_text("how-claude-code-works.md"),
        NOW,
    )

    assert "전역 탐색" not in document.markdown
    assert "이 페이지가 도움이 되었나요?" not in document.markdown
