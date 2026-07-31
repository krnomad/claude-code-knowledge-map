import { describe, expect, it } from "vitest";

import * as data from "./data";

describe("conceptMapUrl", () => {
  it("keeps generated data inside a GitHub Pages project path", () => {
    expect(data.conceptMapUrl("/claude-code-knowledge-map/")).toBe(
      "/claude-code-knowledge-map/data/concept-map.json"
    );
  });

  it("keeps local serving at the site root", () => {
    expect(data.conceptMapUrl("/")).toBe("/data/concept-map.json");
  });

  it("creates a copyable absolute GitHub Pages asset URL", () => {
    expect(
      data.embeddableAssetUrl(
        "visuals/svg/doc-memory.svg",
        "/claude-code-knowledge-map/",
        "https://krnomad.github.io"
      )
    ).toBe(
      "https://krnomad.github.io/claude-code-knowledge-map/visuals/svg/doc-memory.svg"
    );
  });
});
