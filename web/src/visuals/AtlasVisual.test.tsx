import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { AtlasVisual } from "./AtlasVisual";


const visual = {
  id: "doc-memory",
  title: "프로젝트 기억의 두 층",
  kind: "document",
  description: "기억 구조",
  alt_text: "CLAUDE.md와 자동 메모리의 구조",
  caption: "지속 규칙과 관찰된 학습을 분리합니다.",
  status: "current",
  svg_path: "visuals/svg/doc-memory.svg",
  png_path: "visuals/png/doc-memory.png",
  source_refs: [
    {
      document_id: "memory",
      section_id: "7b23b60755f2",
      anchor: "claude-md-vs-auto-memory",
      sha256: "sha"
    }
  ]
} as const;


describe("Technical Atlas visual", () => {
  it("opens an accessible lightbox with downloads and source navigation", async () => {
    const user = userEvent.setup();
    render(<AtlasVisual visual={visual} onOpenSource={() => undefined} />);

    expect(screen.getByRole("img", { name: visual.alt_text })).toBeVisible();
    await user.click(screen.getByRole("button", { name: /확대/ }));

    expect(screen.getByRole("dialog", { name: visual.title })).toBeVisible();
    const svgLink = screen.getByRole("link", { name: "SVG 임베드 열기" });
    expect(svgLink.getAttribute("href")).toMatch(/^https?:\/\//);
    expect(svgLink).toHaveAttribute(
      "href",
      expect.stringContaining("/visuals/svg/doc-memory.svg")
    );
    expect(screen.getByRole("link", { name: "PNG 임베드 열기" }).getAttribute("href"))
      .toMatch(/^https?:\/\//);
    expect(screen.getAllByRole("img", { name: visual.alt_text })[1].getAttribute("src"))
      .toMatch(/^https?:\/\//);
    expect(screen.getAllByText("문서 기반 재구성")).toHaveLength(2);
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});
