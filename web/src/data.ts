import type { ConceptMapPayload } from "./types";

export async function loadConceptMap(): Promise<ConceptMapPayload> {
  const response = await fetch("/data/concept-map.json");
  if (!response.ok) {
    throw new Error(`개념 지도 데이터를 불러오지 못했습니다: ${response.status}`);
  }
  return response.json() as Promise<ConceptMapPayload>;
}

