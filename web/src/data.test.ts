import { describe, expect, it } from "vitest";

import { conceptMapUrl } from "./data";

describe("conceptMapUrl", () => {
  it("keeps generated data inside a GitHub Pages project path", () => {
    expect(conceptMapUrl("/claude-code-knowledge-map/")).toBe(
      "/claude-code-knowledge-map/data/concept-map.json"
    );
  });

  it("keeps local serving at the site root", () => {
    expect(conceptMapUrl("/")).toBe("/data/concept-map.json");
  });
});
