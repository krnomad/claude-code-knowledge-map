from pathlib import Path

import pytest

from claude_map.models import DocumentSpec
from claude_map.normalize import (
    SourceDriftError,
    normalize_document,
    parse_markdown_sections,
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


def test_parser_ignores_h1_inside_attributed_code_fence() -> None:
    markdown = """# 문서 제목

## 예시

```markdown CLAUDE.md theme={null}
# 코드 스타일
- ES 모듈을 사용하세요
```

## 다음

본문
"""

    title, sections = parse_markdown_sections(markdown)

    assert title == "문서 제목"
    assert [section.heading for section in sections] == ["예시", "다음"]


def test_parser_ignores_secondary_h1_in_mdx_example_data() -> None:
    markdown = """# 문서 제목

## 지도

example: `# Local environment
.env

# API credentials
config/secrets.json`,

## 다음

본문
"""

    _, sections = parse_markdown_sections(markdown)

    assert [section.heading for section in sections] == ["지도", "다음"]


def test_parser_uses_official_html_heading_tags_and_preserves_anchors() -> None:
    markdown = """# 문서 제목

## Commands

이 제목은 인터랙티브 예제 데이터입니다.

<h2 id="the-agentic-loop">
  에이전트 루프
</h2>

루프 설명

<h3 id="tools">
  도구
</h3>

도구 설명
"""

    _, sections = parse_markdown_sections(markdown)

    assert [section.heading for section in sections] == ["에이전트 루프", "도구"]
    assert [section.level for section in sections] == [2, 3]
    assert [section.source_anchor for section in sections] == [
        "the-agentic-loop",
        "tools",
    ]
