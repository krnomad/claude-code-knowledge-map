import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { DocumentReader } from "./DocumentReader";


const catalog = {
  count: 11,
  mirror: {
    repository: "krnomad/claude-code-docs",
    commit: "e5f0432c",
    updated_at: "2026-07-31T09:05:51Z",
    status: "local"
  },
  groups: [
    {
      id: "core-concepts",
      title: "핵심 개념",
      count: 5,
      document_ids: ["how-claude-code-works"]
    },
    {
      id: "using-claude-code",
      title: "Claude Code 사용하기",
      count: 6,
      document_ids: ["memory"]
    }
  ],
  documents: [
    {
      id: "how-claude-code-works",
      title: "Claude Code의 작동 방식",
      category: "core-concepts",
      official_url: "https://code.claude.com/docs/ko/how-claude-code-works",
      data_path: "data/docs/how-claude-code-works.json",
      visual_id: "doc-how-claude-code-works"
    },
    {
      id: "memory",
      title: "Claude가 프로젝트를 기억하는 방법",
      category: "using-claude-code",
      official_url: "https://code.claude.com/docs/ko/memory",
      data_path: "data/docs/memory.json",
      visual_id: "doc-memory"
    }
  ]
} as const;

const document = {
  id: "memory",
  title: "Claude가 프로젝트를 기억하는 방법",
  category: "using-claude-code",
  official_url: "https://code.claude.com/docs/ko/memory",
  mirror_commit: "e5f0432c",
  mirror_updated_at: "2026-07-31T09:05:51Z",
  markdown_sha256: "sha",
  visual_id: "doc-memory",
  toc: [
    {
      id: "claude-md-vs-auto-memory",
      source_id: "7b23b60755f2",
      heading: "CLAUDE.md vs 자동 메모리",
      level: 2
    },
    {
      id: "view-and-edit-with-/memory",
      source_id: "inline-code-heading",
      heading: "`/memory`로 보기 및 편집",
      level: 3
    }
  ],
  sections: [],
  markdown:
    "# Claude가 프로젝트를 기억하는 방법\n\n"
    + "## CLAUDE.md vs 자동 메모리\n\n본문\n\n"
    + "### `/memory`로 보기 및 편집\n\n세부 본문"
} as const;


describe("full-screen document reader", () => {
  it("shows the large local reader with grouped documents and table of contents", () => {
    render(
      <DocumentReader
        catalog={catalog}
        document={document}
        section="claude-md-vs-auto-memory"
        fromConcept="context-memory"
        onOpenDocument={vi.fn()}
        onBack={vi.fn()}
      />
    );

    expect(screen.getByRole("button", { name: "전체 지도" })).toBeVisible();
    expect(screen.getByText("로컬 미러")).toBeVisible();
    expect(screen.getByRole("navigation", { name: "문서 목록" })).toHaveTextContent(
      "Claude Code 사용하기"
    );
    expect(screen.getByRole("navigation", { name: "문서 목차" })).toHaveTextContent(
      "CLAUDE.md vs 자동 메모리"
    );
    expect(screen.getByRole("article")).toHaveTextContent("본문");
    expect(screen.getByRole("heading", { name: "/memory로 보기 및 편집" })).toHaveAttribute(
      "id",
      "view-and-edit-with-/memory"
    );
    expect(screen.getByRole("link", { name: /공식 원문/ })).toHaveAttribute(
      "href",
      document.official_url
    );
  });

  it("opens another local document and returns to the prior map concept", async () => {
    const user = userEvent.setup();
    const onOpenDocument = vi.fn();
    const onBack = vi.fn();
    render(
      <DocumentReader
        catalog={catalog}
        document={document}
        section={null}
        fromConcept="context-memory"
        onOpenDocument={onOpenDocument}
        onBack={onBack}
      />
    );

    await user.click(screen.getByRole("button", { name: "Claude Code의 작동 방식" }));
    expect(onOpenDocument).toHaveBeenCalledWith("how-claude-code-works", null);
    await user.click(screen.getByRole("button", { name: "전체 지도" }));
    expect(onBack).toHaveBeenCalledWith("context-memory");
  });

  it("routes every local body link through the reader and keeps external links external", async () => {
    const user = userEvent.setup();
    const onOpenDocument = vi.fn();
    const linkedDocument = {
      ...document,
      markdown:
        "# Claude가 프로젝트를 기억하는 방법\n\n"
        + "## CLAUDE.md vs 자동 메모리\n\n"
        + "[다른 보관 문서](#doc=how-claude-code-works&section=the-agentic-loop)\n\n"
        + "[현재 문서 섹션](#claude-md-vs-auto-memory)\n\n"
        + "[범위 밖 공식 문서](https://code.claude.com/docs/ko/model-config)\n\n"
        + "![로컬 공식 다이어그램](data/docs/assets/agent-loop.svg)"
    } as const;
    render(
      <DocumentReader
        catalog={catalog}
        document={linkedDocument}
        section={null}
        fromConcept="context-memory"
        onOpenDocument={onOpenDocument}
        onBack={vi.fn()}
      />
    );

    await user.click(screen.getByRole("link", { name: "다른 보관 문서" }));
    expect(onOpenDocument).toHaveBeenCalledWith("how-claude-code-works", "the-agentic-loop");
    await user.click(screen.getByRole("link", { name: "현재 문서 섹션" }));
    expect(onOpenDocument).toHaveBeenCalledWith("memory", "claude-md-vs-auto-memory");
    expect(screen.getByRole("link", { name: "범위 밖 공식 문서" })).toHaveAttribute(
      "target",
      "_blank"
    );
    expect(screen.getByRole("img", { name: "로컬 공식 다이어그램" }).getAttribute("src"))
      .toMatch(/^https?:\/\//);
  });

  it("collapses both sidebars for focus mode", async () => {
    const user = userEvent.setup();
    render(
      <DocumentReader
        catalog={catalog}
        document={document}
        section={null}
        fromConcept={null}
        onOpenDocument={vi.fn()}
        onBack={vi.fn()}
      />
    );

    await user.click(screen.getByRole("button", { name: "문서 목록 접기" }));
    await user.click(screen.getByRole("button", { name: "목차 접기" }));
    expect(screen.getByTestId("reader-shell")).toHaveClass("focus-mode");
  });
});
