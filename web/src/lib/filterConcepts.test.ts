import { describe, expect, it } from "vitest";

import type { ConceptCluster } from "../types";
import { filterConcepts } from "./filterConcepts";

const clusters = [
  {
    id: "context-memory",
    title: "기억과 맥락",
    definition: "Claude가 판단에 사용하는 정보 구조",
    keywords: ["CLAUDE.md", "컨텍스트", "메모리"],
    sources: [{ title: "Claude Code 메모리 관리", section_heading: "CLAUDE.md 파일" }]
  },
  {
    id: "safety-control",
    title: "안전과 통제",
    definition: "행동 범위와 승인 경계를 정하는 구조",
    keywords: ["권한 모드", "샌드박스", "승인"],
    sources: [{ title: "권한 관리", section_heading: "권한 모드" }]
  },
  {
    id: "extension",
    title: "능력 확장",
    definition: "에이전트 루프에 전문 능력을 더하는 방법",
    keywords: ["Skills", "MCP", "hooks"],
    sources: [{ title: "기능 개요", section_heading: "MCP" }]
  }
] as ConceptCluster[];

describe("filterConcepts", () => {
  it.each([
    ["CLAUDE.md", ["context-memory"]],
    ["권한 모드", ["safety-control"]],
    ["  mCp  ", ["extension"]]
  ])("maps %s to the matching big concept", (query, expectedIds) => {
    expect(filterConcepts(clusters, query).map((cluster) => cluster.id)).toEqual(expectedIds);
  });

  it("returns the complete forest for an empty query", () => {
    expect(filterConcepts(clusters, "  ")).toEqual(clusters);
  });
});
