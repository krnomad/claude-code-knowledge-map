import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { App } from "./App";
import type { ConceptMapPayload } from "./types";


const fixturePayload: ConceptMapPayload = {
  generated_at: "2026-07-30T00:00:00Z",
  source_count: 11,
  title: "Claude Code 지식 지도",
  description: "11개 공식 문서를 다섯 개의 큰 개념으로 재구성한 학습용 아틀라스",
  documents: [
    {
      id: "how-claude-code-works",
      title: "Claude Code의 작동 방식",
      category: "core-concepts",
      url: "https://code.claude.com/docs/ko/how-claude-code-works"
    }
  ],
  clusters: [
    {
      id: "context-memory",
      title: "기억과 맥락",
      eyebrow: "02 · CONTEXT",
      definition: "Claude가 현재 판단에 사용하는 정보 구조입니다.",
      why_it_matters: "긴 작업에서 중요한 규칙을 유지할 수 있습니다.",
      core_questions: ["무엇이 들어가는가?", "무엇이 남는가?", "무엇이 사라지는가?"],
      keywords: ["CLAUDE.md", "컨텍스트", "메모리", "압축", "캐시"],
      explanation: "컨텍스트는 현재 작업대입니다.",
      example: "지속 규칙은 CLAUDE.md에 둡니다.",
      related_concept_ids: ["agent-system", "extension"],
      sources: [
        {
          document_id: "how-claude-code-works",
          section_id: "context",
          title: "Claude Code의 작동 방식",
          section_heading: "컨텍스트 윈도우",
          url: "https://code.claude.com/docs/ko/how-claude-code-works#the-context-window"
        }
      ]
    },
    {
      id: "agent-system",
      title: "작동 원리",
      eyebrow: "01 · SYSTEM",
      definition: "모델과 도구가 반복하는 에이전트 시스템입니다.",
      why_it_matters: "행동과 검증을 이해할 수 있습니다.",
      core_questions: ["어떻게 보는가?", "어떻게 행동하는가?", "어떻게 검증하는가?"],
      keywords: ["에이전트", "모델", "도구", "검증", "루프"],
      explanation: "루프가 정보를 다시 판단에 넣습니다.",
      example: "테스트를 실행하고 수정한 뒤 다시 확인합니다.",
      related_concept_ids: ["context-memory", "extension"],
      sources: []
    },
    {
      id: "extension",
      title: "능력 확장",
      eyebrow: "05 · EXTEND",
      definition: "핵심 루프에 전문 능력을 더합니다.",
      why_it_matters: "목표에 맞는 최소 확장을 고를 수 있습니다.",
      core_questions: ["무엇을 더하는가?", "언제 쓰는가?", "비용은 무엇인가?"],
      keywords: ["Skills", "MCP", "hooks", "subagents", "plugins"],
      explanation: "확장은 서로 다른 책임을 가집니다.",
      example: "외부 조회는 MCP로 연결합니다.",
      related_concept_ids: ["agent-system", "context-memory"],
      sources: []
    }
  ]
};


describe("Claude Code knowledge map", () => {
  it("opens a concept and exposes its source-backed learning panel", async () => {
    const user = userEvent.setup();
    render(<App initialData={fixturePayload} />);

    const conceptButton = screen.getByRole("button", { name: /기억과 맥락/ });
    expect(within(conceptButton).getByText("관련 문서 1")).toBeVisible();

    await user.click(conceptButton);

    expect(screen.getByRole("heading", { name: "기억과 맥락" })).toBeVisible();
    expect(screen.getByText("핵심 질문")).toBeVisible();
    expect(screen.getByRole("heading", { name: "문서로 이어서 읽기" })).toBeVisible();
    expect(
      screen.getByRole("link", { name: "Claude Code의 작동 방식 본문 열기" })
    ).toHaveAttribute(
      "href",
      "#doc=how-claude-code-works&section=the-context-window&from=context-memory"
    );
    expect(screen.getByRole("link", { name: /공식 원문/ })).toHaveAttribute(
      "href",
      expect.stringContaining("#the-context-window")
    );
  });

  it("returns from a selected concept to the complete forest", async () => {
    const user = userEvent.setup();
    render(<App initialData={fixturePayload} />);

    await user.click(screen.getByRole("button", { name: /기억과 맥락/ }));
    await user.click(screen.getByRole("button", { name: /전체 지도/ }));

    expect(screen.queryByRole("complementary")).not.toBeInTheDocument();
  });

  it("moves between related concepts without leaving the atlas", async () => {
    const user = userEvent.setup();
    render(<App initialData={fixturePayload} />);

    await user.click(screen.getByRole("button", { name: /기억과 맥락/ }));
    await user.click(screen.getByRole("button", { name: /관련 개념 작동 원리/ }));

    expect(screen.getByRole("heading", { name: "작동 원리" })).toBeVisible();
  });

  it("finds a big concept from a familiar keyword without hiding the forest", async () => {
    const user = userEvent.setup();
    render(<App initialData={fixturePayload} />);

    const search = screen.getByRole("searchbox", { name: "키워드로 큰 개념 찾기" });
    await user.type(search, "mCp");

    expect(screen.getByText("1개 큰 개념에서 찾음")).toBeVisible();
    expect(screen.getByRole("button", { name: /능력 확장/ })).toHaveAttribute(
      "data-match",
      "true"
    );
    expect(screen.getByRole("button", { name: /작동 원리/ })).toHaveAttribute(
      "data-match",
      "false"
    );

    await user.keyboard("{Escape}");
    expect(search).toHaveValue("");
    expect(screen.getByText("3개 큰 개념을 한눈에")).toBeVisible();
  });

  it("exposes the full document library from the map header", () => {
    render(<App initialData={fixturePayload} />);

    expect(screen.getByRole("button", { name: "문서 보관함 열기" })).toBeVisible();
  });
});
